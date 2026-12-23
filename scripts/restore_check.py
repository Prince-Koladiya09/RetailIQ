"""Rehearse a local SQLite restore without touching the live workspace."""

import json
import shutil
import sqlite3
import tempfile
from pathlib import Path

from retailiq.data import digest
from retailiq.db import home

with tempfile.TemporaryDirectory() as tmp:
    target = Path(tmp) / "restore"
    target.mkdir()
    with (
        sqlite3.connect(f"file:{home / 'metadata.db'}?mode=ro", uri=True) as source,
        sqlite3.connect(target / "restore.db") as copy,
    ):
        source.backup(copy)
        assert copy.execute("pragma integrity_check").fetchone()[0] == "ok"
        count = 0
        for org, raw in copy.execute(
            "select org,result from jobs where state='succeeded' and task='import'"
        ):
            folder = Path(digest(org.encode())) / json.loads(raw)["snapshot"]
            if not (target / folder).exists():
                shutil.copytree(home / folder, target / folder)
            for name, meta in json.loads(raw)["files"].items():
                assert (
                    digest((target / folder / (name + ".parquet")).read_bytes()) == meta["sha256"]
                )
            count += 1
        assert count
        print(count, "import manifests verified")
    source.close()
    copy.close()
