import hashlib
import json
import os
import tempfile
from pathlib import Path

import pandas as pd

from .db import home


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate(t):
    for name, key in dict(customers="user", products="sku", orders="order", items="line").items():
        if t[name].empty or t[name][key].isna().any() or not t[name][key].is_unique:
            raise ValueError("invalid " + name)
    o, i = t["orders"], t["items"]
    o["time"] = pd.to_datetime(o.time, utc=True, errors="raise")
    if o.time.isna().any() or o.currency.nunique() != 1 or o.currency.isna().any():
        raise ValueError("invalid time or currency")
    for col, parent in [
        (o.user, t["customers"].user),
        (i.order, o.order),
        (i.sku, t["products"].sku),
    ]:
        if not col.isin(parent).all():
            raise ValueError("missing reference")
    if not i.qty.between(1, 100000).all() or not i.price.between(0, 1e8).all():
        raise ValueError("invalid amount")


def publish(org: str, source: str, t: dict, seed: int | None = None):
    validate(t)
    return store(org, source, t, seed, t["orders"].currency.iloc[0], str(t["orders"].time.max()))


def store(org, source, t, seed, currency, as_of, lineage=None):
    base = home / digest(org.encode())
    base.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        path = Path(tmp) / "snapshot"
        path.mkdir()
        files = {}
        for name, frame in t.items():
            if not name.isidentifier():
                raise ValueError("invalid table")
            p = path / (name + ".parquet")
            frame.to_parquet(p, index=False)
            files[name] = dict(
                rows=len(frame), sha256=digest(p.read_bytes()), columns=list(frame.columns)
            )
        m = dict(
            source=source,
            synthetic=source == "retail_demo",
            seed=seed,
            files=files,
            currency=currency,
            as_of=as_of,
            eligibility={
                k: k in t
                for k in ["inventory", "reviews", "events", "fraud", "experiments", "images"]
            },
        )
        if lineage is not None:
            m["lineage"] = lineage
            m["eligibility"]["fraud"] = "transactions" in t
        body = json.dumps(m, sort_keys=True)
        key = digest(body.encode())
        (path / "manifest.json").write_text(body)
        try:
            os.rename(path, base / key)
        except OSError:
            if not (base / key).exists():
                raise
        return dict(snapshot=key, **m)


def read(org: str, key: str):
    if len(key) != 64 or any(x not in "0123456789abcdef" for x in key):
        raise ValueError("bad snapshot")
    path = home / digest(org.encode()) / key
    raw = (path / "manifest.json").read_text()
    if digest(raw.encode()) != key:
        raise ValueError("manifest changed")
    tables = {}
    for name, meta in json.loads(raw)["files"].items():
        p = path / (name + ".parquet")
        if digest(p.read_bytes()) != meta["sha256"]:
            raise ValueError("data changed")
        tables[name] = pd.read_parquet(p)
    return tables
