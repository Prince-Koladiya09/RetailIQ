"""Offline CPU training on publisher archives. The API reads only score tables."""

import gzip
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupShuffleSplit
from torch import nn

ROOT = Path(".local/datasets")
OUT = ROOT / "ready" / "neural"
STORE = Path(".local/checkpoints")
results = []


def fit(name, model, x, y, loss, epochs=4):
    opt = torch.optim.Adam([v for v in model.parameters() if v.requires_grad], lr=0.003)
    curve = []
    for _ in range(epochs):
        model.train()
        total = 0.0
        for idx in torch.randperm(len(x)).split(128):
            opt.zero_grad()
            err = loss(model(x[idx]), y[idx])
            err.backward()
            opt.step()
            total += err.item() * len(idx)
        curve.append(total / len(x))
    model.eval()
    path = STORE / (name + ".pt")
    torch.save(model.state_dict(), path)
    return dict(
        model=name,
        train=len(x),
        epochs=epochs,
        loss_start=curve[0],
        loss_end=curve[-1],
        version=hashlib.sha256(path.read_bytes()).hexdigest(),
    )


def record(info, source, n, metric, value, baseline):
    row = dict(
        **info, source=source, test=n, metric=metric, value=float(value), baseline=float(baseline)
    )
    print(row, flush=True)
    results.append(row)


@torch.no_grad()
def infer(model, x):
    return torch.cat([model(batch) for batch in x.split(128)])


def images():
    def data(split, n):
        def read(kind, offset):
            with gzip.open(
                ROOT / f"{split}-{kind}-idx{3 if kind == 'images' else 1}-ubyte.gz"
            ) as f:
                return torch.from_numpy(
                    np.frombuffer(f.read(), dtype="uint8", offset=offset).copy()
                )

        return read("images", 16).view(-1, 1, 28, 28)[:n].float() / 255, read("labels", 8)[
            :n
        ].long()

    x, y = data("train", 18000)
    a, b = data("t10k", 5000)
    # Transfer the encoder learned by reconstruction on disjoint training images.
    enc = nn.Sequential(
        nn.Conv2d(1, 12, 3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(12, 24, 3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
    )
    auto = nn.Sequential(
        enc,
        nn.ConvTranspose2d(24, 12, 2, 2),
        nn.ReLU(),
        nn.ConvTranspose2d(12, 1, 2, 2),
        nn.Sigmoid(),
    )
    info = fit("Autoencoder", auto, x[:8000], x[:8000], nn.MSELoss())
    record(
        info,
        "Fashion-MNIST",
        len(a),
        "Pixel MSE",
        ((infer(auto, a) - a) ** 2).mean(),
        ((a - x[:8000].mean(0)) ** 2).mean(),
    )
    enc.requires_grad_(False)
    cnn = nn.Sequential(enc, nn.Flatten(), nn.Linear(24 * 7 * 7, 96), nn.ReLU(), nn.Linear(96, 10))
    info = fit("CNN transfer", cnn, x[8000:], y[8000:], nn.CrossEntropyLoss(), 6)
    record(
        info,
        "Fashion-MNIST",
        len(a),
        "Accuracy",
        (infer(cnn, a).argmax(1) == b).float().mean(),
        (b == y[8000:].mode().values).float().mean(),
    )


class Sequence(nn.Module):
    def __init__(self, cell):
        super().__init__()
        self.encoder = cell(1, 24, batch_first=True)
        self.out = nn.Linear(24, 1)

    def forward(self, x):
        return self.out(self.encoder(x)[0][:, -1]).flatten()


def demand():
    d = pd.read_parquet(ROOT / "ready/m5/daily.parquet")
    y = torch.tensor(d.units.values, dtype=torch.float32)
    mu, std = y[:-180].mean(), y[:-180].std()
    w = ((y - mu) / std).unfold(0, 29, 1)
    x, t = w[:, :-1, None], w[:, -1]
    for cell in (nn.RNN, nn.LSTM, nn.GRU):
        model = Sequence(cell)
        info = fit(cell.__name__, model, x[:-180], t[:-180], nn.MSELoss(), 15)
        record(
            info,
            "M5 daily units",
            180,
            "One-step MAE",
            (infer(model, x[-180:]) - t[-180:]).abs().mean() * std,
            (y[-187:-7] - y[-180:]).abs().mean(),
        )


class Text(nn.Module):
    def __init__(self, size):
        super().__init__()
        self.embed = nn.Embedding(size, 32, padding_idx=0)
        self.pos = nn.Parameter(torch.randn(1, 40, 32) * 0.02)
        self.encoder = nn.TransformerEncoderLayer(32, 4, 64, batch_first=True)
        self.out = nn.Linear(32, 3)

    def forward(self, x):
        z = self.encoder(self.embed(x) + self.pos, src_key_padding_mask=x == 0)
        return self.out((z * (x != 0).unsqueeze(-1)).sum(1) / (x != 0).sum(1, keepdim=True))


def sentiment():
    with zipfile.ZipFile(ROOT / "brazilian-ecommerce.zip") as z:
        df = (
            pd.read_csv(z.open("olist_order_reviews_dataset.csv"))
            .dropna(subset=["review_comment_message"])
            .head(18000)
        )
    text = [
        " ".join(re.findall(r"[a-zà-ú]+", v.lower())) or "vazio" for v in df.review_comment_message
    ]
    train, test = next(
        GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(text, groups=text)
    )
    vocab = {
        word: i + 2
        for i, (word, _) in enumerate(
            Counter(w for j in train for w in text[j].split()).most_common(8000)
        )
    }
    (STORE / "vocabulary.json").write_text(json.dumps(vocab))
    x = torch.tensor([([vocab.get(w, 1) for w in s.split()] + [0] * 40)[:40] for s in text])
    y = torch.tensor(np.sign(df.review_score.to_numpy() - 3) + 1).long()
    model = Text(len(vocab) + 2)
    info = fit("Transformer", model, x[train], y[train], nn.CrossEntropyLoss(), 5)
    record(
        info,
        "Olist reviews",
        len(test),
        "Macro F1",
        f1_score(y[test], infer(model, x[test]).argmax(1), average="macro"),
        f1_score(y[test], np.full(len(test), y[train].mode().values.item()), average="macro"),
    )


if __name__ == "__main__":
    torch.manual_seed(42)
    torch.set_num_threads(3)
    STORE.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True, parents=True)
    demand()
    images()
    sentiment()
    path = OUT / "scores.parquet"
    pd.DataFrame(results).to_parquet(path, index=False)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    (OUT / "source.json").write_text(
        json.dumps(
            dict(
                archive="CPU training reports",
                sha256=sha,
                files=dict(scores=dict(rows=len(results), sha256=sha)),
            )
        )
    )
