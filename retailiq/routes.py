import json
import os

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from .artifacts import load
from .auth import Identity, identity
from .catalog import COMMON, EXTRA, available, catalog
from .db import audit, engine, uid
from .jobs import submit
from .runner import MODELS, TASKS

router = APIRouter(prefix="/api/v1")


class Command(BaseModel):
    task: str
    source: str | None = None
    snapshot: str = Field(default="", max_length=64)
    seed: int = Field(default=42, ge=0, le=1000000)
    config: dict[str, float] = Field(default_factory=dict, max_length=15)


def get(c, user, id):
    row = c.execute(
        text("select * from jobs where org=:org and id=:id"), dict(org=user.org, id=id)
    ).first()
    if not row:
        raise HTTPException(404, "Job unavailable")
    return row


@router.get("/session")
def session(user: Identity = Depends(identity)):
    return dict(
        **user._asdict(),
        tasks=TASKS,
        datasets=catalog(user.org),
        real_only=os.getenv("RETAIL_REAL_ONLY") == "1",
    )


@router.get("/jobs")
def jobs(
    user: Identity = Depends(identity),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    task: str = "",
):
    with engine.connect() as c:
        return [
            dict(
                id=r.id,
                state=r.state,
                source=json.loads(r.result or "{}").get("source") if r.task == "import" else None,
                currency=json.loads(r.result or "{}").get("currency")
                if r.task == "import"
                else None,
                task=r.task,
                created=r.created,
                snapshot=json.loads(r.args).get("snapshot")
                or json.loads(r.result or "{}").get("snapshot"),
            )
            for r in c.execute(
                text(
                    "select id,state,created,task,args,case when task='import' then result end as result from jobs where org=:org and (:task='' or task=:task) order by created desc,id limit :n offset :offset"
                ),
                dict(org=user.org, n=limit, offset=offset, task=task),
            )
        ]


@router.get("/jobs/{id}")
@router.get("/runs/{id}")
@router.get("/reports/{id}")
def detail(id: str, user: Identity = Depends(identity)):
    with engine.connect() as c:
        row = get(c, user, id)
        result = json.loads(row.result or "{}")
        alias = c.scalar(
            text(
                "select current_id from aliases where org=:org and task=:task and snapshot=:snapshot"
            ),
            dict(org=user.org, task=row.task, snapshot=result.get("snapshot", "")),
        )
        return dict(
            id=row.id,
            task=row.task,
            state=row.state,
            result=result,
            champion=alias,
            attempt=row.attempt,
        )


@router.post("/runs", status_code=202)
@router.post("/reports", status_code=202)
def create(
    body: Command,
    user: Identity = Depends(identity),
    idempotency_key: str = Header(default="", max_length=128),
):
    if user.role == "viewer" or (body.task in MODELS and user.role == "analyst"):
        raise HTTPException(403, "Insufficient role")
    if body.task == "import":
        if body.source is None and os.getenv("RETAIL_REAL_ONLY") == "1":
            raise HTTPException(422, "Choose a registered source")
        params: dict = dict(seed=body.seed)
        if body.source is not None:
            if user.org != "demo" or not available(body.source):
                raise HTTPException(422, "Dataset is unavailable. Prepare the local archive first.")
            params = dict(catalog=body.source)
    else:
        if body.task not in TASKS and body.task not in {"fraud", "neural"}:
            raise HTTPException(422, "Unknown task")
        with engine.connect() as c:
            rows = c.execute(
                text(
                    "select result from jobs where org=:org and task='import' and state='succeeded'"
                ),
                dict(org=user.org),
            )
            m = next(
                (
                    d
                    for d in map(lambda r: json.loads(r.result), rows)
                    if d["snapshot"] == body.snapshot
                ),
                None,
            )
        if not m:
            raise HTTPException(404, "Snapshot unavailable")
        source = m["source"]
        if m["synthetic"] and os.getenv("RETAIL_REAL_ONLY") == "1":
            raise HTTPException(422, "Select an observed dataset")
        if source in EXTRA and body.task not in COMMON + EXTRA[source]:
            raise HTTPException(422, "This dataset does not support that analysis.")
        if body.task == "fraud" and source != "ieee":
            raise HTTPException(422, "Requires labeled IEEE-CIS transactions")
        if body.task == "neural" and source != "neural":
            raise HTTPException(422, "Requires neural evaluation artifacts")
        if (
            not m["synthetic"]
            and source != "hillstrom"
            and body.task in ["experiment", "causal", "vision", "simulation"]
        ):
            raise HTTPException(422, "Requires synthetic fixture")
        if body.task == "reviews" and not m["eligibility"]["reviews"]:
            raise HTTPException(422, "Missing review data")
        params = dict(snapshot=body.snapshot, config=body.config)
    try:
        id = submit(user.org, user.actor, idempotency_key or uid(), body.task, params)
    except ValueError:
        raise HTTPException(409, "Conflicting submission")
    return dict(job_id=id, status_url="/api/v1/jobs/" + id)


@router.post("/jobs/{id}/cancel")
def cancel(id: str, user: Identity = Depends(identity)):
    with engine.begin() as c:
        r = get(c, user, id)
        if user.actor != r.actor and user.role != "admin":
            raise HTTPException(403, "Owner required")
        changed = c.execute(
            text("update jobs set state='canceled' where id=:id and state in ('queued','running')"),
            dict(id=id),
        )
        if not changed.rowcount:
            raise HTTPException(409, "Job finished")
        audit(c, user.org, user.actor, "cancel", id)
    return dict(state="canceled")


class Approval(BaseModel):
    expected: str | None
    reason: str = Field(min_length=3, max_length=200)


@router.post("/models/{id}/{action}")
def promote(id: str, action: str, body: Approval, user: Identity = Depends(identity)):
    if user.role != "admin":
        raise HTTPException(403, "Admin required")
    with engine.begin() as c:
        row = get(c, user, id)
        if (
            action not in ["promote", "rollback"]
            or row.task not in MODELS
            or row.state != "succeeded"
        ):
            raise HTTPException(409, "Not eligible")
        result = json.loads(row.result)
        d = dict(org=user.org, task=row.task, snapshot=result["snapshot"], id=id)
        where = "org=:org and task=:task and snapshot=:snapshot"
        old = c.execute(text("select * from aliases where " + where), d).first()
        if (old.current_id if old else None) != body.expected:
            raise HTTPException(409, "Refresh model state")
        if action == "rollback":
            if not old or old.current_id != id or not old.previous_id:
                raise HTTPException(409, "No previous version")
            d["id"] = old.previous_id
            result = json.loads(get(c, user, old.previous_id).result)
        _, card = load(user.org, result["version"])
        if card["snapshot"] != d["snapshot"] or card["task"] != row.task or card["schema"] != 1:
            raise HTTPException(409, "Wrong artifact")
        if old:
            if d["id"] == old.current_id:
                raise HTTPException(409, "Already promoted")
            changed = c.execute(
                text(
                    "update aliases set previous_id=current_id,current_id=:id where "
                    + where
                    + " and current_id=:expected"
                ),
                dict(**d, expected=body.expected),
            )
        else:
            changed = c.execute(
                text(
                    "insert into aliases values (:org,:task,:snapshot,:id,null) on conflict do nothing"
                ),
                d,
            )
        if not changed.rowcount:
            raise HTTPException(409, "Concurrent change")
        audit(c, user.org, user.actor, action + ":" + body.reason, d["id"])
    return dict(champion=d["id"])


@router.post("/exports/{id}")
def export(id: str, user: Identity = Depends(identity)):
    with engine.begin() as c:
        r = get(c, user, id)
        if (
            r.task
            not in [
                "overview",
                "profile",
                "baskets",
                "forecast",
                "inventory",
                "price",
                "simulation",
                "experiment",
                "causal",
                "segments",
            ]
            or r.state != "succeeded"
        ):
            raise HTTPException(403, "Aggregate exports only")
        audit(c, user.org, user.actor, "export", id)
        return json.loads(r.result)


@router.get("/metrics")
def metrics(user: Identity = Depends(identity)):
    from fastapi.responses import PlainTextResponse

    if user.role != "admin":
        raise HTTPException(403, "Admin required")
    with engine.connect() as c:
        rows = c.execute(
            text(
                "select state,count(*) as n,sum(attempt) as attempts from jobs where org=:org group by state"
            ),
            dict(org=user.org),
        )
        return PlainTextResponse(
            "".join(
                f'retailiq_jobs{{state="{r.state}"}} {r.n}\nretailiq_attempts{{state="{r.state}"}} {r.attempts}\n'
                for r in rows
            )
        )


@router.get("/predictions/{task}/{snapshot}")
def published(task: str, snapshot: str, user: Identity = Depends(identity)):
    with engine.connect() as c:
        id = c.scalar(
            text(
                "select current_id from aliases where org=:org and task=:task and snapshot=:snapshot"
            ),
            dict(org=user.org, task=task, snapshot=snapshot),
        )
        if not id or task not in ["churn", "sales", "clv"]:
            raise HTTPException(404, "No published predictions")
        data = json.loads(get(c, user, id).result)
        return {
            k: data[k]
            for k in ("task", "version", "snapshot", "as_of", "units", "horizon", "predictions")
        }


@router.post("/anomalies/{id}/review")
def review(id: str, line: str, disposition: str, user: Identity = Depends(identity)):
    import time

    if user.role == "viewer":
        raise HTTPException(403, "Review role required")
    if disposition not in ["investigate", "dismiss", "escalate"]:
        raise HTTPException(422, "Unknown disposition")
    with engine.begin() as c:
        r = get(c, user, id)
        if (
            r.task != "anomalies"
            or r.state != "succeeded"
            or not any(
                a["line"] == line
                for m in json.loads(r.result)["detectors"].values()
                for a in m["alerts"]
            )
        ):
            raise HTTPException(404, "Alert unavailable")
        c.execute(
            text("insert into reviews values (:key,:org,:job,:line,:actor,:disposition,:ts)"),
            dict(
                key=uid(),
                org=user.org,
                job=id,
                line=line,
                actor=user.actor,
                disposition=disposition,
                ts=time.time(),
            ),
        )
        audit(c, user.org, user.actor, disposition, id)
    return dict(recorded=True, verified_label=False)


class CustomerFeatures(BaseModel):
    recency: float = Field(ge=0, le=90)
    frequency: int = Field(ge=1, le=100000)
    monetary: float = Field(ge=0, le=1e12)
    units: int = Field(ge=1, le=10000000)


@router.post("/predictions/{task}/{snapshot}")
def score_customer(
    task: str, snapshot: str, features: CustomerFeatures, user: Identity = Depends(identity)
):
    """Score a 90-day history using only the currently approved artifact."""
    import pandas as pd

    from .features import SCHEMA

    if user.role == "viewer":
        raise HTTPException(403, "Analysis role required")
    if task not in ("sales", "churn", "clv"):
        raise HTTPException(422, "Unsupported scoring task")
    with engine.connect() as c:
        id = c.scalar(
            text(
                "select current_id from aliases where org=:org and task=:task and snapshot=:snapshot"
            ),
            dict(org=user.org, task=task, snapshot=snapshot),
        )
        if not id:
            raise HTTPException(404, "No promoted model")
        result = json.loads(get(c, user, id).result)
    model, card = load(user.org, result["version"])
    if card.get("schema") != 1 or (card["task"], card["snapshot"]) != (task, snapshot):
        raise HTTPException(409, "Incompatible model")
    x = pd.DataFrame([features.model_dump()], columns=SCHEMA)
    prediction = model.predict_proba(x)[0, 1] if task == "churn" else model.predict(x)[0]
    with engine.begin() as c:
        audit(c, user.org, user.actor, "score", id)
    return dict(
        value=float(prediction),
        task=task,
        snapshot=snapshot,
        model_id=id,
        version=result["version"],
        units=result["units"],
        horizon=result["horizon"],
    )
