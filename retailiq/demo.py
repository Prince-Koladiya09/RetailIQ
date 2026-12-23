import numpy as np
import pandas as pd


def demo(seed: int = 42, n: int = 200, days: int = 1095) -> dict[str, pd.DataFrame]:
    r = np.random.default_rng(seed)
    users = np.arange(n)
    rates = r.uniform(0.003, 0.04, n)
    day, user = np.where(r.random((days, n)) < rates)
    ids = np.arange(len(user))
    times = pd.Timestamp("2022-01-01", tz="UTC") + pd.to_timedelta(day, "D")
    products = np.arange(16)
    sku = r.integers(0, 16, len(ids))
    pair = (sku + r.integers(1, 5, len(ids))) % 16
    p = np.r_[sku, pair]
    anomaly = r.random(len(p)) < 0.01
    items = pd.DataFrame(
        dict(
            line=np.arange(len(p)),
            order=np.tile(ids, 2),
            sku=p,
            qty=np.where(anomaly, 30, 1),
            price=5 + 2 * p,
        )
    )
    amount = items.eval("qty*price").groupby(items.order).sum()
    rating = r.integers(1, 6, len(ids))
    reviews = [
        ("slow delivery" if x < 3 else "average service" if x == 3 else "excellent quality")
        + f" item {i % 50}"
        for i, x in enumerate(rating)
    ]
    return dict(
        customers=pd.DataFrame(dict(user=users)),
        products=pd.DataFrame(dict(sku=products, category=products % 4)),
        orders=pd.DataFrame(
            dict(order=ids, user=user, time=times, status="delivered", currency="USD")
        ),
        items=items,
        payments=pd.DataFrame(dict(order=ids, amount=amount)),
        events=pd.DataFrame(dict(user=user, time=times, kind="purchase")),
        truth=pd.DataFrame(dict(line=items.line, anomaly=anomaly)),
        inventory=pd.DataFrame(
            dict(sku=products, stock=r.integers(1, 30, len(products)), site="A", time=times.max())
        ),
        reviews=pd.DataFrame(dict(order=ids, rating=rating, body=reviews)),
    )
