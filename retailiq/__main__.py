import json
import sys
import time

from sqlalchemy import text

from .auth import token
from .db import engine, migrate, uid
from .jobs import submit, work
from .runner import TASKS


def demo(command):
    migrate()
    if command == "migrate":
        return
    if command == "token":
        print(token(sys.argv[2] if len(sys.argv) > 2 else "admin"))
        return
    key = ""
    for task in [
        "import",
        *(TASKS if command in ["demo", "benchmark"] else ["overview", "profile", "features"]),
    ]:
        start = time.perf_counter()
        params = (
            {}
            if task == "import"
            else dict(snapshot=key, config={"cost": 10} if task == "price" else {})
        )
        job = submit(
            "demo", "admin", uid() if command == "benchmark" else "demo-v1-" + task, task, params
        )
        while True:
            with engine.connect() as c:
                row = c.execute(text("select * from jobs where id=:id"), dict(id=job)).one()
            if row.state in ["failed", "canceled"]:
                raise RuntimeError((task, row.result))
            if row.state == "succeeded":
                break
            if not work():
                time.sleep(0.2)
        result = json.loads(row.result)
        key = result["snapshot"]
        print(
            task,
            round(time.perf_counter() - start, 3),
            {
                k: result[k]
                for k in (
                    "orders",
                    "winner",
                    "test",
                    "baseline",
                    "macro_f1",
                    "evaluation",
                    "effect",
                    "status",
                    "hit_at_3",
                )
                if k in result
            },
            flush=True,
        )


if __name__ == "__main__":
    demo(sys.argv[1])
