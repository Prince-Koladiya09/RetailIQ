"""Local administrator import. No network access or user-specified server paths."""

import json
import os
import sys
import tempfile
from pathlib import Path

import pandas as pd

from .data import digest, publish
from .db import home, migrate
from .jobs import submit
from .olist import olist


def stage(folder: Path, source: str, license_id: str):
    if not license_id.strip() or source not in ("olist", "parquet"):
        raise ValueError("provide source and license")
    base = home / digest(b"demo") / "raw"
    base.mkdir(exist_ok=True, parents=True)
    names = ["customers", "products", "orders", "items"]
    paths = (
        [f"{name}.parquet" for name in names]
        if source == "parquet"
        else [f"olist_{name}_dataset.csv" for name in [*names[:3], "order_items"]]
    )
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        stage = Path(tmp) / "raw"
        stage.mkdir()
        hashes = {}
        for name in paths:
            p = folder / name
            if p.is_symlink() or not p.is_file() or p.stat().st_size > 100_000_000:
                raise ValueError("invalid import")
            data = p.read_bytes()
            hashes[name] = digest(data)
            (stage / name).write_bytes(data)
        key = digest(json.dumps([hashes, license_id], sort_keys=True).encode())
        if not (base / key).exists():
            os.rename(stage, base / key)
    return submit(
        "demo",
        "admin",
        "raw-" + key,
        "import",
        dict(raw=key, source=source, license_id=license_id, hashes=hashes),
    )


def ingest(org, params):
    path = home / digest(org.encode()) / "raw" / params["raw"]
    for name, h in params["hashes"].items():
        if digest((path / name).read_bytes()) != h:
            raise ValueError("raw checksum mismatch")
    tables = (
        olist(path)
        if params["source"] == "olist"
        else {
            k: pd.read_parquet(path / (k + ".parquet"))
            for k in ["customers", "products", "orders", "items"]
        }
    )
    return dict(**publish(org, params["source"], tables), lineage=params)


if __name__ == "__main__":
    migrate()
    print(stage(Path(sys.argv[2]), sys.argv[1], sys.argv[3]))
