import os
import time
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, text

home = Path(os.getenv("RETAIL_HOME", ".local"))
home.mkdir(exist_ok=True, parents=True)
engine = create_engine(
    os.getenv("DATABASE_URL", f"sqlite:///{home}/metadata.db"), pool_pre_ping=True
)


def uid() -> str:
    return str(uuid4())


def migrate():
    with engine.begin() as c:
        c.execute(text("create table if not exists revisions(name text primary key)"))
        for p in sorted(Path(__file__).with_name("sql").glob("*.sql")):
            if c.scalar(text("select 1 from revisions where name=:n"), dict(n=p.name)):
                continue
            for s in p.read_text().split(";"):
                if s.strip():
                    c.execute(text(s))
            c.execute(text("insert into revisions values (:n)"), dict(n=p.name))


def audit(c, org, actor, action, resource):
    c.execute(
        text("insert into audit values (:id,:org,:actor,:action,:resource,:ts)"),
        dict(id=uid(), org=org, actor=actor, action=action, resource=resource, ts=time.time()),
    )
