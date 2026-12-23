"""Source-specific reporting without inventing dates, customers or prices."""


def report(t, task):
    if "scores" in t:
        return dict(evaluations=t["scores"].to_dict("records"))
    if "campaign" in t:
        from .campaign import analyze

        return dict(
            outcomes=[analyze(t["campaign"], metric) for metric in ("conversion", "visit", "spend")]
        )
    if task == "profile":
        return {
            name: dict(rows=len(a), missing=a.isna().sum().to_dict(), stats=a.describe().to_dict())
            for name, a in t.items()
        }
    if "daily" in t:
        d, c = t["daily"], t["catalog"]
        if task == "overview":
            return dict(
                units=int(d.units.sum()),
                stores=c.store_id.nunique(),
                products=c.item_id.nunique(),
                days=len(d),
                monthly_units=d.groupby(d.date.str[:7]).units.sum().to_dict(),
            )
        if task == "features":
            return dict(
                version=1,
                cut=d.date.iloc[-1],
                previous_week=int(d.units.iloc[-8:-1].sum()),
                previous_four_weeks=int(d.units.iloc[-29:-1].sum()),
                departments=c.groupby("dept_id").units.sum().to_dict(),
            )
        if task == "forecast":
            from .forecast import backtest

            return dict(
                as_of=d.date.iloc[-1],
                horizon_days=7,
                scope="First 20 item-store series, units sold",
                series={
                    k: dict(
                        **backtest(t["series"][k].to_numpy(float)),
                        history=t["series"][k].tail(28).tolist(),
                    )
                    for k in t["series"]
                    if k != "date"
                },
            )
    if "transactions" in t:
        x = t["transactions"]
        if task == "overview":
            return dict(
                transactions=len(x),
                fraud_labels=int(x.isFraud.sum()),
                prevalence=x.isFraud.mean(),
                mean_amount=x.TransactionAmt.mean(),
            )
        if task == "features":
            history = x[x.TransactionDT < x.TransactionDT.quantile(0.8)]
            return dict(
                version=1,
                training_rows=len(history),
                amount_quantiles=history.TransactionAmt.quantile([0.1, 0.5, 0.9, 0.99]).to_dict(),
                cut_seconds=int(history.TransactionDT.max()),
            )
        if task == "fraud":
            from .fraud import evaluate

            return evaluate(x)
    if "sample" in t:
        p = t["products"]
        if task == "overview":
            return dict(
                **t["summary"].iloc[0].to_dict(),
                products=len(p),
                items=int(p.purchases.sum()),
                popular=p.nlargest(20, "purchases")[["product_name", "purchases"]].to_dict(
                    "records"
                ),
            )
        if task == "features":
            top = p.nlargest(50, "purchases").copy()
            top["reorder_rate"] = top.reorders / top.purchases
            return dict(
                version=1,
                scope="Top 50 products by purchases",
                products=top[["product_name", "purchases", "reorder_rate"]].to_dict("records"),
            )
        if task == "baskets":
            from collections import Counter
            from itertools import combinations

            groups = t["sample"].groupby("order_id").product_id
            n = len(groups)
            pairs = Counter(
                pair for _, items in groups for pair in combinations(sorted(set(items)), 2)
            )
            counts = t["sample"].product_id.value_counts()
            names = p.set_index("product_id").product_name
            return dict(
                orders=n,
                scope="Order IDs through 50,000",
                rules=[
                    dict(
                        source=names[a],
                        target=names[b],
                        count=count,
                        support=count / n,
                        confidence=count / counts[a],
                        lift=count * n / (counts[a] * counts[b]),
                    )
                    for (a, b), count in pairs.most_common(50)
                ],
            )
    raise ValueError("Unsupported analysis")
