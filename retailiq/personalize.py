"""Implicit item similarity with chronological holdout and permitted repeat purchases."""

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.preprocessing import normalize


def personalized(x):
    cut = x.time.max() - pd.Timedelta(days=30)

    def fit(frame):
        users, ids = pd.factorize(frame.user)
        products, skus = pd.factorize(frame.sku)
        m = csr_matrix((np.ones(len(frame)), (users, products)), shape=(len(ids), len(skus)))
        m.data[:] = 1
        vectors = normalize(m, axis=0)
        pop = np.asarray(m.sum(0)).ravel()

        def rank(user):
            if user not in ids:
                return np.argsort(-pop, kind="stable")[:5], pop
            row = m[ids.get_loc(user)]
            affinity = (row @ vectors.T @ vectors).toarray()[0]
            affinity[row.indices] -= 1
            scores = affinity / max(1, affinity.max()) + 0.15 * pop / pop.max()
            return np.argsort(-scores, kind="stable")[:5], scores

        return rank, skus, np.argsort(-pop, kind="stable")[:5]

    rank, skus, pop = fit(x[x.time < cut])
    metrics = []
    for user, a in x[x.time >= cut].groupby("user"):
        truth = set(a.sku)
        top, _ = rank(user)
        hits = np.array([k in truth for k in skus[top]])
        metrics.append(
            [hits.mean(), hits.sum() / len(truth), len(set(skus[pop]) & truth) / len(truth)]
        )
    if not metrics:
        raise ValueError("empty holdout")
    rank, skus, pop = fit(x)
    rankings = {}
    for user in x.sort_values("time", ascending=False).user.unique()[:500]:
        top, scores = rank(user)
        rankings[str(user)] = [dict(sku=str(skus[i]), score=float(scores[i])) for i in top]
    return dict(
        cut=str(cut),
        users=len(metrics),
        precision=np.mean(metrics, 0)[0],
        recall=np.mean(metrics, 0)[1],
        baseline=np.mean(metrics, 0)[2],
        rankings=rankings,
        popular=list(map(str, skus[pop])),
        method="Cosine co-purchases with popularity prior. Last 30 days held out. Repeat purchases allowed. Latest 500 active accounts for serving.",
    )
