import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from statsmodels.tsa.holtwinters import SimpleExpSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

from .features import DAY


def predict(a, h, name):
    if name == "naive":
        return np.repeat(a[-1], h)
    if name == "weekly":
        return np.resize(a[-7:], h)
    if name == "ets":
        return SimpleExpSmoothing(a, initialization_method="estimated").fit().forecast(h)
    if name == "sarima":
        return np.maximum(
            0,
            SARIMAX(a, order=(1, 0, 0), seasonal_order=(1, 0, 0, 7), trend="c")
            .fit(disp=False, maxiter=15)
            .forecast(h),
        )
    windows = np.lib.stride_tricks.sliding_window_view(a, 8)
    model = GradientBoostingRegressor(n_estimators=20, random_state=42).fit(
        windows[:, :7], windows[:, 7]
    )
    result = list(a)
    for _ in range(h):
        result.append(max(0.0, model.predict([result[-7:]])[0]))
    return np.asarray(result[-h:])


def backtest(y, h=7, advanced=False):
    if len(y) < 3 * h + 30 or not np.isfinite(y).all():
        raise ValueError("insufficient daily history")
    names = ["weekly", "naive", "ets", "boost"] + (["sarima"] if advanced else [])
    errors = {
        name: np.concatenate([predict(y[: -i * h], h, name) - y[-i * h :][:h] for i in [3, 2]])
        for name in names
    }
    scores = {n: np.abs(e).mean() for n, e in errors.items()}
    winner = min(names, key=lambda n: scores[n])
    radius = np.quantile(np.abs(errors[winner]), 0.9)
    train = y[:-h]
    test = y[-h:]
    err = predict(train, h, winner) - test
    scale = np.abs(train[7:] - train[:-7]).mean()
    mae = np.abs(err).mean()
    future = predict(y, h, winner)
    return dict(
        winner=winner,
        validation_mae=scores,
        mae=mae,
        weekly_mae=np.abs(test - predict(train, h, "weekly")).mean(),
        bias=err.mean(),
        mase=mae / scale if scale else None,
        wape=np.abs(err).sum() / test.sum() if test.sum() else None,
        coverage=float((np.abs(err) <= radius).mean()),
        units=future.tolist(),
        low=np.maximum(0, future - radius).tolist(),
        high=(future + radius).tolist(),
    )


def forecast(x):
    daily = (
        x.groupby([x.time.dt.floor("D"), "sku"])
        .qty.sum()
        .unstack(fill_value=0)
        .asfreq("D", fill_value=0)
    )
    if daily.shape[1] > 100:
        raise ValueError("select at most 100 SKUs")
    rows = {str(k): backtest(v.to_numpy(float)) for k, v in daily.items()}
    return dict(
        dates=[str((daily.index[-1] + i * DAY).date()) for i in range(1, 8)],
        series=rows,
        total=np.sum([v["units"] for v in rows.values()], axis=0).tolist(),
        warning="Missing days assumed zero sales. Stockouts may censor demand. Bounds use validation absolute errors.",
    )


def m5(sales, calendar):
    days = pd.read_csv(calendar, usecols=["d", "date"]).set_index("d").date
    data = pd.read_csv(sales, nrows=100)
    return data.melt(
        ["item_id", "store_id"],
        value_vars=[k for k in data if k.startswith("d_")],
        var_name="d",
        value_name="qty",
    ).join(days, on="d", validate="many_to_one")
