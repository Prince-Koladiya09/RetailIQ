

def lines(t):
    o = t["orders"]
    return (
        o[o.status.isin(["delivered", "completed"])]
        .merge(t["items"], on="order", validate="one_to_many")
        .eval("sales=price*qty")
    )


def overview(t):
    x = lines(t)
    if x.empty:
        raise ValueError("No completed orders")
    month = x.time.dt.strftime("%Y-%m")
    cohort = month.groupby(x.user).transform("min")
    active = x.groupby([cohort.rename("first"), month.rename("month")]).user.nunique().reset_index()
    active["retention"] = active.user / active.groupby("first").user.transform("first")
    count = x.order.nunique()
    return dict(
        revenue=float(x.sales.sum()),
        orders=count,
        aov=float(x.sales.sum() / count),
        customers=x.user.nunique(),
        trend=x.groupby(month).sales.sum().to_dict(),
        products=x.groupby("sku").sales.sum().to_dict(),
        cohorts=active.to_dict("records"),
    )


def profile(t):
    x = lines(t)
    num = x[["qty", "price", "sales"]]
    q = num.quantile(0.75)
    return dict(
        nulls=x.isna().sum().to_dict(),
        duplicates=int(x.duplicated().sum()),
        types=x.dtypes.astype(str).to_dict(),
        stats=num.describe().to_dict(),
        skew=num.skew().to_dict(),
        high_outliers=(num > q + 1.5 * (q - num.quantile(0.25))).sum().to_dict(),
        correlation=num.corr().to_dict(),
        categories=x.sku.value_counts().head(30).to_dict(),
    )
