"""Submit at most one drift review per snapshot per UTC date."""

import json
from datetime import datetime, timezone

from sqlalchemy import text

from .db import engine
from .jobs import submit


def enqueue():
    today = datetime.now(timezone.utc).date().isoformat()
    with engine.connect() as c:
        rows = c.execute(
            text("select org,actor,result from jobs where task='import' and state='succeeded'")
        ).all()
    for row in rows:
        manifest = json.loads(row.result)
        if "orders" not in manifest["files"]:
            continue
        key = manifest["snapshot"]
        submit(row.org, row.actor, f"drift:{row.actor}:{key}:{today}", "drift", dict(snapshot=key))


if __name__ == "__main__":
    enqueue()
