import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

with tempfile.TemporaryDirectory() as tmp:
    env = dict(
        os.environ,
        RETAIL_HOME=tmp,
        DATABASE_URL="sqlite:///" + str(Path(tmp) / "db.sqlite"),
        API_URL="http://127.0.0.1:8000",
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )
    py = [sys.executable, "-m"]
    subprocess.run(py + ["retailiq", "demo"], env=env, check=True)
    session = subprocess.check_output(py + ["retailiq", "token"], env=env, text=True).strip()
    processes = []
    try:
        for cmd in [
            py + ["uvicorn", "retailiq.api:app", "--port", "8000", "--log-level", "warning"],
            py + ["retailiq.jobs"],
            ["node", "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", "3100"],
        ]:
            processes.append(subprocess.Popen(cmd, cwd="web" if cmd[0] == "node" else ".", env=env))
        for i in range(60):
            if any(p.poll() is not None for p in processes):
                raise RuntimeError("startup failed")
            try:
                for url in ["http://127.0.0.1:8000/health/ready", "http://127.0.0.1:3100"]:
                    urlopen(url, timeout=1).close()
                break
            except OSError:
                time.sleep(0.5)
        subprocess.run(
            ["node", "node_modules/@playwright/test/cli.js", "test", "--timeout=60000"],
            cwd="web",
            env=dict(env, TEST_TOKEN=session),
            check=True,
        )
    finally:
        for p in processes:
            p.terminate()
        for p in processes:
            p.wait()
