import json

import pandas as pd
import pytest

from retailiq import catalog
from retailiq.data import digest
from retailiq.runner import run


def test_real_catalog(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "BASE", tmp_path)
    assert not catalog.available("../")
    assert not catalog.catalog("other")
    dest = tmp_path / "ieee"
    dest.mkdir()
    x = pd.DataFrame(
        dict(
            TransactionID=[1, 2], TransactionDT=[1, 2], TransactionAmt=[10.0, 20.0], isFraud=[0, 1]
        )
    )
    p = dest / "transactions.parquet"
    x.to_parquet(p)
    (dest / "source.json").write_text(
        json.dumps(
            dict(
                archive="test",
                sha256="fixture",
                files=dict(transactions=dict(rows=2, sha256=digest(p.read_bytes()))),
            )
        )
    )
    m = catalog.ingest_catalog("demo", "ieee")
    assert not m["synthetic"]
    result = run("demo", "overview", dict(snapshot=m["snapshot"]))
    assert result["prevalence"] == 0.5 and "revenue" not in result
    with pytest.raises(ValueError):
        catalog.ingest_catalog("other", "ieee")
    p.write_bytes(b"broken")
    with pytest.raises(ValueError):
        catalog.ingest_catalog("demo", "ieee")
