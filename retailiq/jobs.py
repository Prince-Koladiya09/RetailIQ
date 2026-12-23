import json
import time

from sqlalchemy import text

from .data import publish
from .db import audit, engine, uid
from .demo import demo


def submit(org, actor, token, task, params):
    args = json.dumps(params, sort_keys=True, allow_nan=False)
    with engine.begin() as c:
        d = dict(id=uid(), org=org, actor=actor, token=token, task=task, args=args, now=time.time())
        c.execute(
            text(
                "insert into jobs values (:id,:org,:actor,:token,:task,:args,'queued',:now,0,0,null) on conflict(org,token) do nothing"
            ),
            d,
        )
        row = c.execute(text("select * from jobs where org=:org and token=:token"), d).one()
        if (row.task, row.args, row.actor) != (task, args, actor):
            raise ValueError("token conflict")
        if row.id == d["id"]:
            audit(c, org, actor, task, row.id)
        return row.id


def execute(org, task, params):
    if task == "import":
        if "catalog" in params:
            from .catalog import ingest_catalog

            return ingest_catalog(org, params["catalog"])
        if "raw" in params:
            from .importer import ingest

            return ingest(org, params)
        return publish(org, "retail_demo", demo(**params), params.get("seed", 42))
    from .runner import run

    return run(org, task, params)


def work():
    with engine.begin() as c:
        where = "(state='queued' or (state='running' and lease<:now))"
        row = c.execute(
            text(
                f"update jobs set state='running',lease=:deadline,attempt=attempt+1 where id=(select id from jobs where {where} order by created limit 1) and {where} returning *"
            ),
            dict(now=time.time(), deadline=time.time() + 900),
        ).first()
    if not row:
        return False
    try:
        if row.attempt > 3:
            raise TimeoutError()
        result = json.dumps(
            execute(row.org, row.task, json.loads(row.args)), allow_nan=False, default=str
        )
        state = "succeeded"
    except Exception as exc:
        result = json.dumps(dict(error=type(exc).__name__))
        state = "failed"
    with engine.begin() as c:
        c.execute(
            text(
                "update jobs set result=:result,state=:state where id=:id and attempt=:attempt and state='running'"
            ),
            dict(id=row.id, result=result, state=state, attempt=row.attempt),
        )
    return True


if __name__ == "__main__":
    while True:
        if not work():
            time.sleep(1)
