"""Randomization-based intent-to-treat comparisons for the Hillstrom study."""

import numpy as np
from scipy.stats import chisquare, norm
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import confint_proportions_2indep, proportions_ztest


def analyze(frame, metric="conversion"):
    if metric not in ("visit", "conversion", "spend"):
        raise ValueError("unsupported outcome")
    arms = ["No E-Mail", "Mens E-Mail", "Womens E-Mail"]
    groups = [frame.loc[frame.segment == k, metric].to_numpy(float) for k in arms]
    if any(len(v) < 30 or not np.isfinite(v).all() for v in groups):
        raise ValueError("invalid experiment")
    control = groups[0]
    rows = []
    for label, v in zip(arms[1:], groups[1:]):
        effect = v.mean() - control.mean()
        if metric == "spend":
            se = np.sqrt(v.var(ddof=1) / len(v) + control.var(ddof=1) / len(control))
            if se == 0:
                raise ValueError("constant outcome")
            low, high = effect + np.array([-1, 1]) * norm.ppf(0.975) * se
            p = 2 * norm.sf(abs(effect / se))
        else:
            if not set(np.r_[v, control]).issubset({0.0, 1.0}) or np.ptp(np.r_[v, control]) == 0:
                raise ValueError("invalid binary endpoint")
            low, high = confint_proportions_2indep(
                v.sum(), len(v), control.sum(), len(control), method="newcomb"
            )
            _, p = proportions_ztest([v.sum(), control.sum()], [len(v), len(control)])
        rows.append(
            dict(arm=label, n=len(v), average=v.mean(), effect=effect, low=low, high=high, p=p)
        )
    for r, p in zip(rows, multipletests([r["p"] for r in rows], method="holm")[1]):
        r["adjusted"] = p
    return dict(
        metric=metric,
        control=control.mean(),
        control_n=len(control),
        sample=len(frame),
        arms=rows,
        srm=chisquare(list(map(len, groups))).pvalue,
        assumption="Two-week intention-to-treat effect vs no email. Assumes randomized assignment, complete follow-up and no interference. Pointwise 95% intervals. Holm correction within each outcome.",
    )
