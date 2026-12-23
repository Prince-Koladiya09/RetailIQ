import re

import numpy as np
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.model_selection import GroupShuffleSplit


def clean(body):
    return re.sub(r"\S+@\S+|\d{7,}", " private ", str(body).lower()).strip()


def reviews(frame):
    frame = frame.dropna(subset=["body", "rating"]).head(20000)
    text = frame.body.map(clean).to_numpy()
    y = np.sign(frame.rating.to_numpy() - 3)
    train, test = next(
        GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42).split(text, groups=text)
    )
    vector = TfidfVectorizer(max_features=3000)
    a = vector.fit_transform(text[train])
    b = vector.transform(text[test])
    model = LogisticRegression().fit(a, y[train])
    pred = model.predict(b)
    unique, counts = np.unique(y[train], return_counts=True)
    majority = np.full(len(test), unique[counts.argmax()])
    topics = NMF(n_components=3, random_state=42, init="random").fit(a)
    return dict(
        labels="Weak rating labels, negative / neutral / positive",
        sentiment=dict(
            zip(["negative", "neutral", "positive"], [int((pred == i).sum()) for i in (-1, 0, 1)])
        ),
        samples=len(test),
        baseline=f1_score(y[test], majority, average="macro"),
        macro_f1=f1_score(y[test], pred, average="macro"),
        confusion=confusion_matrix(y[test], pred).tolist(),
        confidence=model.predict_proba(b).max(1).mean(),
        topics=[
            vector.get_feature_names_out()[row.argsort()[-4:]].tolist()
            for row in topics.components_
        ],
        counts=np.bincount(topics.transform(b).argmax(1), minlength=3).tolist(),
    ), (vector, model, topics)
