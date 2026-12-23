"""Prepare downloaded publisher archives outside the application process."""

import hashlib
import json
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from retailiq.data import validate
from retailiq.olist import olist

ROOT = Path(".local/datasets")


def specialized(source, z):
    if source == "instacart":
        products = pd.read_csv(z.open("products.csv")).set_index("product_id")
        products["purchases"] = 0
        products["reorders"] = 0
        samples = []
        for name in ["order_products__prior.csv", "order_products__train.csv"]:
            for part in pd.read_csv(z.open(name), chunksize=500000):
                groups = part.groupby("product_id").reordered.agg(["sum", "size"])
                products.loc[groups.index, "purchases"] += groups["size"]
                products.loc[groups.index, "reorders"] += groups["sum"]
                samples.append(part.loc[part.order_id <= 50000, ["order_id", "product_id"]])
        orders = pd.read_csv(z.open("orders.csv"), usecols=["user_id", "eval_set", "order_id"])
        orders = orders[orders.eval_set != "test"]
        return dict(
            products=products.reset_index(),
            sample=pd.concat(samples, ignore_index=True),
            summary=pd.DataFrame([dict(customers=orders.user_id.nunique(), orders=len(orders))]),
        )
    if source == "ieee":
        x = pd.read_csv(
            z.open("train_transaction.csv"),
            usecols=["TransactionID", "TransactionDT", "TransactionAmt", "isFraud"],
        )
        if x.TransactionID.duplicated().any() or set(x.isFraud) != {0, 1}:
            raise ValueError("invalid labels")
        return dict(transactions=x.sort_values("TransactionDT"))
    raise ValueError("unknown dataset")


def online(z):
    from io import BytesIO

    from openpyxl import load_workbook

    book = load_workbook(BytesIO(z.read("online_retail_II.xlsx")), read_only=True, data_only=True)
    frames = []
    for sheet in book:
        rows = sheet.values
        fields = next(rows)
        df = pd.DataFrame.from_records(rows, columns=fields)
        if frames:
            df = df[~df.Invoice.isin(frames[0].Invoice)]
        frames.append(df)
    book.close()
    x = pd.concat(frames, ignore_index=True)
    x = x[
        (x.Quantity > 0)
        & (x.Price > 0)
        & x["Customer ID"].notna()
        & x.Invoice.notna()
        & x.StockCode.notna()
    ].copy()
    x["order"] = x.Invoice.astype(str)
    x["sku"] = x.StockCode.astype(str)
    x["user"] = x["Customer ID"].astype(int).astype(str)
    x["time"] = pd.to_datetime(x.InvoiceDate).dt.tz_localize("Europe/London").dt.tz_convert("UTC")
    # The second worksheet starts before the first one ends. Keep complete invoices once.
    return dict(
        customers=x[["user"]].drop_duplicates(),
        products=x[["sku"]].drop_duplicates().assign(category=None),
        orders=x[["order", "user", "time"]]
        .drop_duplicates("order")
        .assign(status="completed", currency="GBP"),
        items=pd.DataFrame(
            dict(line=range(len(x)), order=x.order, sku=x.sku, qty=x.Quantity, price=x.Price)
        ),
    )


def extract(source, z):
    if source == "hillstrom":
        campaign = pd.read_csv(z.open(z.namelist()[0]))
        if (
            set(campaign.segment) != {"No E-Mail", "Mens E-Mail", "Womens E-Mail"}
            or campaign.isna().any().any()
        ):
            raise ValueError("Incomplete campaign")
        return dict(campaign=campaign)
    if source == "online":
        return online(z)
    if source == "olist":
        with tempfile.TemporaryDirectory() as folder:
            for name in ["orders", "customers", "order_items", "products"]:
                z.extract(f"olist_{name}_dataset.csv", folder)
            t = olist(Path(folder))
            reviews = pd.read_csv(
                z.open("olist_order_reviews_dataset.csv"),
                usecols=["review_score", "review_comment_message", "order_id"],
            )
            t["reviews"] = reviews.rename(
                columns={
                    "review_score": "rating",
                    "review_comment_message": "body",
                    "order_id": "order",
                }
            ).dropna()
            return t
    if source == "m5":
        calendar = pd.read_csv(z.open("calendar.csv")).set_index("d")
        sales = pd.read_csv(
            z.open("sales_train_evaluation.csv"), dtype={f"d_{i}": "int32" for i in range(1, 1942)}
        )
        days = [k for k in sales if k.startswith("d_")]
        qty = sales[days].astype("int32")
        daily = pd.DataFrame(dict(date=calendar.loc[days, "date"].values, units=qty.sum().values))
        catalog = sales[["item_id", "store_id", "dept_id", "cat_id", "state_id"]].copy()
        catalog["units"] = qty.sum(axis=1)
        series = qty.iloc[:20].T.copy()
        series.columns = sales.id.iloc[:20].tolist()
        series["date"] = daily.date.values
        return dict(daily=daily, catalog=catalog, series=series)
    return specialized(source, z)


def prepare(source, archive):
    with archive.open("rb") as f:
        checksum = hashlib.file_digest(f, "sha256").hexdigest()
    with ZipFile(archive) as z:
        tables = extract(source, z)
    if "items" in tables:
        validate(tables)
    dest = ROOT / "ready" / source
    dest.mkdir(exist_ok=True, parents=True)
    files = {}
    for name, df in tables.items():
        p = dest / (name + ".parquet")
        df.to_parquet(p, index=False)
        with p.open("rb") as f:
            files[name] = dict(rows=len(df), sha256=hashlib.file_digest(f, "sha256").hexdigest())
    (dest / "source.json").write_text(
        json.dumps(dict(archive=archive.name, sha256=checksum, files=files))
    )
    print(source, {k: len(v) for k, v in tables.items()}, flush=True)


if __name__ == "__main__":
    prepare(sys.argv[1], ROOT / sys.argv[2])
