"""Only prepared, operator-mounted datasets may be imported by the demo organization."""

import json

import pandas as pd

from .data import digest, store, validate
from .db import home

SOURCES = {
    "hillstrom": (
        "Hillstrom campaign",
        "customers",
        "campaign",
        "Randomized email assignment with two-week conversion and spend.",
    ),
    "neural": (
        "Neural evaluations",
        "runs",
        "scores",
        "Measured CPU evaluations from Fashion-MNIST, Olist and M5.",
    ),
    "olist": (
        "Olist Brazil",
        "BRL",
        "customers orders products items reviews",
        "Delivered merchandise, excluding freight. São Paulo standard time for repeated hours.",
    ),
    "online": (
        "Online Retail II",
        "GBP",
        "customers orders products items",
        "Positive priced purchases with customer IDs. Overlapping invoices counted once.",
    ),
    "m5": (
        "M5 Walmart",
        "units",
        "daily catalog series",
        "All series in totals. Detailed forecasts cover the first 20 item-store series.",
    ),
    "instacart": (
        "Instacart",
        "items",
        "products summary sample",
        "Prior and training baskets. Pair rules use order IDs up to 50,000. Public Kaggle copy.",
    ),
    "ieee": (
        "IEEE-CIS Fraud",
        "transactions",
        "transactions",
        "Labeled training transactions only. Public Kaggle copy with unspecified license.",
    ),
}
COMMON = ["overview", "profile", "features"]
EXTRA = {
    "olist": ["segments", "anomalies", "drift", "reviews"],
    "online": [
        "segments",
        "anomalies",
        "drift",
        "sales",
        "churn",
        "clv",
        "recommendations",
        "price",
    ],
    "hillstrom": ["experiment", "causal"],
    "neural": ["neural"],
    "ieee": ["fraud"],
    "m5": ["forecast", "inventory"],
    "instacart": ["baskets"],
}
BASE = home / "datasets" / "ready"


def available(source):
    return source in SOURCES and all(
        (BASE / source / file).is_file()
        for file in ["source.json", *[k + ".parquet" for k in SOURCES[source][2].split()]]
    )


def catalog(org):
    if org != "demo":
        return []
    return [
        dict(id=k, name=v[0], description=v[3], available=available(k), tasks=COMMON + EXTRA[k])
        for k, v in SOURCES.items()
    ]


def ingest_catalog(org, source):
    if org != "demo" or not available(source):
        raise ValueError("unavailable source")
    name, unit, keys, note = SOURCES[source]
    folder = BASE / source
    meta = json.loads((folder / "source.json").read_text())
    t = {}
    for k in keys.split():
        path = folder / (k + ".parquet")
        if digest(path.read_bytes()) != meta["files"][k]["sha256"]:
            raise ValueError("prepared data changed")
        t[k] = pd.read_parquet(path)
        if t[k].empty or len(t[k]) != meta["files"][k]["rows"]:
            raise ValueError("row count mismatch")
    end = None
    if "orders" in t:
        validate(t)
        end = str(t["orders"].time.max())
    elif source == "m5":
        end = t["daily"].date.max()
    return store(
        org,
        source,
        t,
        None,
        unit,
        end,
        dict(name=name, scope=note, archive=meta["archive"], sha256=meta["sha256"]),
    )
