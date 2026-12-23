import math

import numpy as np

from . import analytics, features
from .artifacts import save
from .data import digest, read
from .db import home, uid

TASKS = "overview profile features churn sales clv segments anomalies forecast recommendations baskets reviews vision experiment causal inventory price simulation drift".split()
MODELS = {"churn", "sales", "clv", "reviews", "vision"}


def clean(v):
    if isinstance(v, dict):
        return {str(k): clean(val) for k, val in v.items()}
    if isinstance(v, (list, tuple)):
        return [clean(val) for val in v]
    if isinstance(v, np.generic):
        v = v.item()
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return v


def run(org, task, params):
    key = params["snapshot"]
    t = read(org, key)
    if task == "inventory" and "series" in t:
        from .forecast import backtest
        from .inventory import Inventory

        settings = dict(params["config"])
        series = settings.pop("series")
        if series != int(series) or not 1 <= series <= 20:
            raise ValueError("Invalid item")
        name = t["series"].columns[int(series) - 1]
        prediction = backtest(t["series"][name].to_numpy(float))
        settings["demand"] = sum(prediction["units"])
        scenario = Inventory(**settings)
        return clean(
            dict(
                task=task,
                snapshot=key,
                sku=name,
                assumptions=scenario.model_dump(),
                horizon=7,
                **scenario.solve(),
            )
        )
    if "orders" not in t:
        from .benchmarks import report

        return clean(dict(task=task, snapshot=key, **report(t, task)))
    x = analytics.lines(t)
    config = params.get("config", {})
    model = None
    if task == "overview":
        result = analytics.overview(t)
    elif task == "profile":
        result = analytics.profile(t)
    elif task == "features":
        cut = x.time.max().floor("D") + features.DAY
        a = features.rfm(x, cut)
        path = home / digest(org.encode()) / (uid() + ".parquet")
        a.to_parquet(path)
        result = dict(
            version=1,
            cut=str(cut),
            columns=features.SCHEMA,
            rows=len(a),
            artifact=path.name,
            checksum=digest(path.read_bytes()),
        )
    elif task in {"churn", "sales", "clv"}:
        from .supervised import train

        result, model = train(x, task)
        if task == "clv":
            from .survival import survival

            result.update(survival(x))
    elif task == "segments":
        from .segments import segments

        result = segments(x)
    elif task == "anomalies":
        from .risk import anomalies

        result = anomalies(x, t.get("truth"))
    elif task == "forecast":
        from .forecast import forecast

        result = forecast(x)
    elif task == "recommendations":
        from .personalize import personalized
        from .rank import recommend

        result = personalized(x) if t["orders"].currency.iloc[0] == "GBP" else recommend(t, x)
    elif task == "baskets":
        from .basket import basket

        result = basket(x)
    elif task == "reviews":
        from .language import reviews

        result, model = reviews(t["reviews"])
    elif task == "vision":
        from .images import swatches
        from .vision import vision

        result, model = vision(*swatches())
        result["source"] = "synthetic RGB fixtures"
    elif task == "experiment":
        from .design import Plan
        from .experiment import randomized

        result = randomized(Plan(**config))
    elif task == "causal":
        from .causal import observational

        result = observational()
    elif task == "inventory":
        from .inventory import Inventory

        result = Inventory(**config).solve()
    elif task == "price":
        from .pricing import Price

        price = Price(**config)
        result = dict(**price.simulate(), assumptions=price.model_dump())
    elif task == "simulation":
        from .policy import simulate

        result = simulate()
    elif task == "drift":
        from .monitor import drift

        result = drift(x)
    else:
        raise ValueError("unknown task")
    card = dict(task=task, snapshot=key, seed=42, schema=1, as_of=str(x.time.max()))
    if model is not None:
        result["version"] = save(org, model, card)
    return clean(dict(**card, **result))
