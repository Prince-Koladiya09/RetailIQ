import json
import os
import tempfile

import joblib

from .data import digest
from .db import home


def save(org, model, card):
    base = home / digest(org.encode()) / "models"
    base.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=base, delete=False) as f:
        joblib.dump((model, card), f)
        path = f.name
    with open(path, "rb") as file:
        key = digest(file.read())
    os.replace(path, base / key)
    if os.getenv("MLFLOW_TRACKING_URI"):
        import mlflow

        with mlflow.start_run():
            mlflow.log_params(json.loads(json.dumps(card)))
            mlflow.log_artifact(str(base / key))
    return key


def load(org, key):
    from io import BytesIO

    if len(key) != 64 or not all(c in "0123456789abcdef" for c in key):
        raise ValueError("invalid artifact")
    raw = (home / digest(org.encode()) / "models" / key).read_bytes()
    if digest(raw) != key:
        raise ValueError("checksum mismatch")
    return joblib.load(BytesIO(raw))
