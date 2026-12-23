import os
import tempfile
from pathlib import Path

import pytest

tmp = tempfile.TemporaryDirectory()
os.environ["RETAIL_HOME"] = tmp.name
os.environ["DATABASE_URL"] = os.getenv("TEST_DB", f"sqlite:///{Path(tmp.name) / 'test.db'}")


@pytest.fixture(scope="session", autouse=True)
def setup():
    from retailiq.db import engine, migrate

    migrate()
    yield
    engine.dispose()
    tmp.cleanup()
