"""Run three complete demo cohorts in an isolated workspace."""

import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil

measurements = []
for i in range(3):
    with tempfile.TemporaryDirectory() as tmp:
        start = time.perf_counter()
        proc = subprocess.Popen(
            [sys.executable, "-m", "retailiq", "benchmark"],
            env=dict(
                os.environ,
                RETAIL_HOME=tmp,
                DATABASE_URL="sqlite:///" + str(Path(tmp) / "isolated.db"),
                OMP_NUM_THREADS="1",
                OPENBLAS_NUM_THREADS="1",
            ),
            stdout=subprocess.PIPE,
            text=True,
        )
        peak = 0
        p = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                peak = max(peak, sum(q.memory_info().rss for q in [p, *p.children(recursive=True)]))
            except psutil.NoSuchProcess:
                break
            time.sleep(0.1)
        if proc.returncode:
            raise RuntimeError("benchmark failed")
        measurements.append(
            dict(
                seconds=time.perf_counter() - start,
                peak_mib=peak / 2**20,
                output=proc.communicate()[0].splitlines(),
            )
        )
times = [m["seconds"] for m in measurements]
print(
    json.dumps(
        dict(
            python=platform.python_version(),
            platform=platform.system(),
            cpu=platform.processor(),
            logical=os.cpu_count(),
            p50=statistics.median(times),
            p95_nearest_rank=max(times),
            runs=measurements,
        ),
        indent=2,
    )
)
