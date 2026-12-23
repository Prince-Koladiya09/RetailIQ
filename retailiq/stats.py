import numpy as np
from scipy import stats


def compare(a, b, seed=42):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if min(len(a), len(b)) < 2 or a.var() + b.var() == 0 or not np.isfinite(np.r_[a, b]).all():
        return dict(warning="Need finite independent samples with variation")
    test = stats.ttest_ind(b, a, equal_var=False)
    ci = test.confidence_interval()
    rng = np.random.default_rng(seed)
    draws = [rng.choice(b, len(b)).mean() - rng.choice(a, len(a)).mean() for _ in range(500)]
    return dict(
        effect=b.mean() - a.mean(),
        p=test.pvalue,
        interval=list(ci),
        bootstrap=np.quantile(draws, [0.025, 0.975]).tolist(),
        mann_whitney=stats.mannwhitneyu(a, b).pvalue,
        anova=stats.f_oneway(a, b).pvalue,
        assumption="Independent units, two-sided Welch test",
    )


def adjusted(p):
    return stats.false_discovery_control(p).tolist()
