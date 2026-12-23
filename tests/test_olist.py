import json

from sqlalchemy import text

from retailiq.analytics import overview
from retailiq.data import read
from retailiq.db import engine
from retailiq.importer import stage
from retailiq.jobs import work


def test_integration_olist(tmp_path):
    for name, body in {
        "orders": "order_id,customer_id,order_purchase_timestamp,order_status\no,c,2020-01-01 12:00:00,delivered",
        "customers": "customer_id,customer_unique_id\nc,u",
        "products": "product_id,product_category_name\np,toys",
        "order_items": "order_id,order_item_id,product_id,price\no,1,p,20.50",
    }.items():
        (tmp_path / f"olist_{name}_dataset.csv").write_text(body)
    id = stage(tmp_path, "olist", "test")
    assert id == stage(tmp_path, "olist", "test")
    while work():
        pass
    with engine.connect() as c:
        m = json.loads(c.scalar(text("select result from jobs where id=:id"), dict(id=id)))
    assert m["currency"] == "BRL" and not any(m["eligibility"].values())
    assert overview(read("demo", m["snapshot"]))["revenue"] == 20.5
