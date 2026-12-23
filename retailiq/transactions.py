import pandas as pd


def instacart(orders, lines):
    x = pd.read_csv(lines, usecols=["order_id", "product_id"]).merge(
        pd.read_csv(orders, usecols=["order_id", "user_id", "order_number"]),
        how="left",
        on="order_id",
        validate="many_to_one",
    )
    if x.isna().any().any():
        raise ValueError("invalid order reference")
    return x.rename(
        columns=dict(order_id="order", user_id="user", product_id="sku", order_number="sequence")
    )


def online(path):
    x = pd.read_csv(path, encoding="latin1").dropna(subset=["CustomerID"])
    x = x[(x.Quantity > 0) & (x.UnitPrice >= 0)]
    return pd.DataFrame(
        dict(
            order=x.InvoiceNo,
            user=x.CustomerID,
            sku=x.StockCode,
            time=pd.to_datetime(x.InvoiceDate),
            qty=x.Quantity,
            price=x.UnitPrice,
        )
    )
