import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity


def rank(x, products, user, k=5, exclude=(), blocked=()):
    m = pd.crosstab(x.user, x.sku).reindex(columns=products.sku, fill_value=0)
    if m.size > 2000000 or m.shape[1] > 1000:
        raise ValueError("catalog exceeds demo budget")
    pop = m.sum().to_numpy(float)
    if user in m.index:
        v = m.loc[user].to_numpy()
        content = pd.get_dummies(products.category).astype(float)
        u, s, vt = np.linalg.svd(m.to_numpy(), full_matrices=False)
        factors = (u[m.index.get_loc(user), :4] * s[:4]) @ vt[:4]
        parts = [pop, v @ cosine_similarity(m.T), v @ cosine_similarity(content), factors]
        scores = np.asarray(sum(p / max(1, p.max()) for p in parts)) / 4
        reason = "history and catalog similarity"
    else:
        scores, reason = pop, "popular products"
    return [
        dict(sku=str(m.columns[i]), score=float(scores[i]), reason=reason)
        for i in np.argsort(-scores, kind="stable")
        if str(m.columns[i]) not in set(map(str, [*blocked, *exclude]))
    ][:k]


def recommend(t, x):
    cut = x.time.quantile(0.9)
    hist = x[x.time < cut]
    future = x[x.time >= cut]
    scores = []
    for user, rows in list(future.groupby("user"))[:30]:
        truth = set(map(str, rows.sku))
        hits = np.array([r["sku"] in truth for r in rank(hist, t["products"], user)])
        discount = 1 / np.log2(np.arange(len(hits)) + 2)
        scores.append(
            [
                hits.mean(),
                sum(hits) / len(truth),
                hits @ discount / discount[: len(truth)].sum(),
                (hits * hits.cumsum() / np.arange(1, len(hits) + 1)).sum()
                / min(len(truth), len(hits)),
            ]
        )
    blocked = []
    if "inventory" in t:
        blocked = t["inventory"].query("stock<=0").sku
    return dict(
        evaluation=dict(
            zip(["precision", "recall", "ndcg", "map"], np.mean(scores, axis=0).tolist())
        ),
        k=5,
        users=len(scores),
        cut=str(cut),
        rankings={
            str(u): rank(x, t["products"], u, blocked=blocked)
            for u in [*list(x.user.unique()[:30]), "new"]
        },
    )
