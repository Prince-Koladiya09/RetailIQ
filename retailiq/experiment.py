import numpy as np
from scipy.stats import chisquare

from .design import Plan
from .stats import compare


def randomized(plan: Plan, seed=42):
    rng = np.random.default_rng(seed)
    z = rng.integers(0, 2, plan.n)
    baseline = rng.normal(30, 10, plan.n)
    y = baseline + plan.effect * z
    counts = np.bincount(z, minlength=2)
    srm = chisquare(counts).pvalue
    return dict(
        evidence="Synthetic randomized ITT, fixed look, 95% intervals",
        plan=plan.model_dump(),
        required_per_arm=plan.per_arm(),
        counts=counts.tolist(),
        srm=srm,
        warning="allocation mismatch"
        if srm < 0.01
        else "underpowered"
        if counts.min() < plan.per_arm()
        else None,
        aa=compare(baseline[z == 0], baseline[z == 1]),
        result=compare(y[z == 0], y[z == 1]),
    )
