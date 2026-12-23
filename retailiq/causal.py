import numpy as np
from scipy.special import expit
from sklearn.linear_model import LogisticRegression


def estimate(x, z, y, seed=42):
    if len(set(z)) != 2 or not np.isfinite(np.c_[x, z, y]).all():
        raise ValueError("missing evidence")
    p = LogisticRegression().fit(x, z).predict_proba(x)[:, 1]
    keep = (p > 0.05) & (p < 0.95)
    if min(sum(keep & (z == j)) for j in [0, 1]) < 30:
        raise ValueError("poor overlap")
    w = np.where(z, 1 / p, 1 / (1 - p)) * keep

    def diff(v, weights):
        return np.average(v[z == 1], axis=0, weights=weights[z == 1]) - np.average(
            v[z == 0], axis=0, weights=weights[z == 0]
        )

    scale = np.maximum(x.std(0), 1e-8)
    smd = np.abs(diff(x, w) / scale)
    if smd.max() > 0.15:
        raise ValueError("residual imbalance")
    rng = np.random.default_rng(seed)
    draws = [diff(y, w * rng.exponential(size=len(y))) for _ in range(300)]
    return dict(
        effect=diff(y, w),
        interval=np.quantile(draws, [0.025, 0.975]).tolist(),
        before=(diff(x, np.ones(len(y))) / scale).tolist(),
        after=smd.tolist(),
        retained=int(keep.sum()),
        assumptions="Synthetic observational trimmed ATE. Requires measured confounding and positivity. Weighted bootstrap conditions on fitted propensity.",
    )


def observational(seed=42):
    r = np.random.default_rng(seed)
    x = r.normal(size=(3000, 1))
    z = r.binomial(1, expit(0.7 * x[:, 0]))
    return estimate(x, z, 3 * x[:, 0] + 2 * z + r.normal(size=len(z)), seed)
