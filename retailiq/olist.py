from pathlib import Path

import pandas as pd


def olist(folder: Path):
    def load(name):
        p = folder / f"olist_{name}_dataset.csv"
        if p.stat().st_size > 100_000_000 or p.is_symlink():
            raise ValueError("invalid source")
        return pd.read_csv(p, dtype=str)

    customers = load("customers")
    orders = load("orders").merge(customers, on="customer_id", how="left", validate="many_to_one")
    products = load("products")
    items = load("order_items")
    return dict(
        customers=pd.DataFrame(dict(user=customers.customer_unique_id.unique())),
        orders=pd.DataFrame(
            dict(
                order=orders.order_id,
                user=orders.customer_unique_id,
                time=pd.to_datetime(orders.order_purchase_timestamp)
                .dt.tz_localize("America/Sao_Paulo", ambiguous="raise", nonexistent="raise")
                .dt.tz_convert("UTC"),
                status=orders.order_status,
                currency="BRL",
            )
        ),
        products=pd.DataFrame(
            dict(sku=products.product_id, category=products.product_category_name)
        ),
        items=pd.DataFrame(
            dict(
                line=items.order_id + "-" + items.order_item_id,
                order=items.order_id,
                sku=items.product_id,
                qty=1,
                price=items.price.astype(float),
            )
        ),
    )
