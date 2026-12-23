import hmac
import os
import secrets
import time
from typing import NamedTuple

from fastapi import Header, HTTPException
from sqlalchemy import text

from .db import engine, home


class Identity(NamedTuple):
    org: str
    actor: str
    role: str


def secret():
    if os.getenv("RETAIL_SECRET"):
        return os.environ["RETAIL_SECRET"].encode()
    path = home / "signing.key"
    if not path.exists():
        try:
            with path.open("xb") as f:
                f.write(secrets.token_bytes(32))
        except FileExistsError:
            pass
    value = path.read_bytes()
    if len(value) != 32:
        raise RuntimeError("key unavailable")
    return value


def token(actor="admin", org="demo", expiry=None):
    raw = f"{org}.{actor}.{expiry or int(time.time() + 28800)}"
    return raw + "." + hmac.digest(secret(), raw.encode(), "sha256").hex()


def identity(authorization: str = Header(default="")):
    try:
        scheme, provided = authorization.split()
        org, actor, expires, _ = provided.split(".")
        if (
            scheme != "Bearer"
            or not hmac.compare_digest(provided, token(actor, org, expires))
            or int(expires) < time.time()
        ):
            raise ValueError()
    except (ValueError, TypeError):
        raise HTTPException(401, "Sign in with a valid access token")
    with engine.connect() as c:
        role = c.scalar(
            text("select role from memberships where org=:org and actor=:actor"),
            dict(org=org, actor=actor),
        )
    if not role:
        raise HTTPException(403, "Membership required")
    return Identity(org, actor, role)
