import numpy as np
from scipy.stats import ks_2samp


def compare(reference, current, threshold=0.2):
    if min(len(reference), len(current)) < 50:
        return dict(status="insufficient samples")
    bins = np.unique(np.r_[-np.inf, np.quantile(reference, np.arange(0.1, 1, 0.1)), np.inf])

    def dist(a):
        counts = np.histogram(a, bins)[0] + 0.5
        return counts / counts.sum()

    a, b = dist(reference), dist(current)
    psi = np.sum((b - a) * np.log(b / a))
    return dict(
        psi=psi,
        ks=ks_2samp(reference, current).statistic,
        status="review" if psi >= threshold else "stable",
    )


def drift(x):
    cut = x.time.quantile(0.8)
    a, b = x[x.time < cut], x[x.time >= cut]
    return dict(
        cut=str(cut),
        reference=len(a),
        current=len(b),
        signals={k: compare(a[k], b[k]) for k in ["qty", "price", "sales"]},
        performance="Requires mature outcomes",
        action="Review only",
    )
