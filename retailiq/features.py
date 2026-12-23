from hashlib import sha256

import numpy as np
import pandas as pd

DAY = pd.Timedelta(days=1)
SCHEMA = ["recency", "frequency", "monetary", "units"]


def rfm(x, cut, window=90):
    hist = x[(x.time < cut) & (x.time >= cut - window * DAY)]
    out = hist.groupby("user").agg(
        recency=("time", "max"),
        frequency=("order", "nunique"),
        monetary=("sales", "sum"),
        units=("qty", "sum"),
    )
    out.recency = (cut - out.recency).dt.total_seconds() / 86400
    return out[SCHEMA]


def sample(x, cut, h, churn=False):
    if cut + h * DAY > x.time.max() + DAY:
        raise ValueError("immature labels")
    a = rfm(x, cut)
    future = x[(x.time >= cut) & (x.time < cut + h * DAY)].groupby("user")
    a["label"] = future.sales.sum().reindex(a.index, fill_value=0)
    if churn:
        a.label = (future.size().reindex(a.index, fill_value=0) == 0).astype(int)
    a["cut"] = cut
    return a


def splits(x, h, churn=False):
    end = x.time.max().floor("D") + DAY
    folds = [sample(x, end - i * h * DAY, h, churn) for i in range(4, 0, -1)]
    if any(len(f) < 10 or (churn and f.label.nunique() < 2) for f in folds):
        raise ValueError("insufficient mature examples")
    return pd.concat(folds[:2]), folds[2], folds[3]


def fingerprint(folds):
    return sha256(
        np.concatenate([pd.util.hash_pandas_object(a[["cut"]]).values for a in folds]).tobytes()
    ).hexdigest()
