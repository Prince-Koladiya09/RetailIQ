import numpy as np


def survival(x):
    """First observed purchase to second, with right censoring."""
    dates = x.drop_duplicates("order").sort_values("time").groupby("user").time.apply(list)
    durations = np.array([((d[1] if len(d) > 1 else x.time.max()) - d[0]).days for d in dates])
    events = np.array([len(d) > 1 for d in dates])
    s = 1.0
    curve = {}
    for day in np.unique(durations):
        s *= 1 - ((durations == day) & events).sum() / (durations >= day).sum()
        curve[str(day)] = s
    return dict(censored=int(sum(~events)), survival=curve)
