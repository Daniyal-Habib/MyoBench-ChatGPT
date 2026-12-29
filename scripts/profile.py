"""Time live loopback requests using a temporary, explicitly non-research workspace."""

from __future__ import annotations

import json
import os
import platform
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import psutil


def measure(home: str) -> dict:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    root = Path(__file__).resolve().parents[1]
    env = os.environ | {"MYOBENCH_HOME": home}
    start = time.perf_counter()
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "myobench.api:app",
            "--port",
            str(port),
            "--host",
            "127.0.0.1",
            "--log-level",
            "warning",
        ],
        cwd=root,
        env=env,
    )
    samples: dict[str, float] = {}
    try:
        worker = psutil.Process(proc.pid)
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}/api/v1/", trust_env=False, timeout=30
        ) as client:
            for _ in range(700):
                try:
                    if client.get("health").is_success:
                        break
                except httpx.TransportError:
                    pass
                if proc.poll() is not None:
                    raise RuntimeError("Server failed")
                time.sleep(0.05)
            else:
                raise TimeoutError("App failed to start")
            samples["startup_ms"] = round((time.perf_counter() - start) * 1000, 2)

            def request(metric: str, url: str, method: str = "GET", **kwargs) -> httpx.Response:
                before = time.perf_counter()
                response = client.request(method, url, **kwargs)
                response.raise_for_status()
                samples[metric + "_ms"] = round((time.perf_counter() - before) * 1000, 2)
                samples["max_sampled_rss_mib"] = max(
                    samples.get("max_sampled_rss_mib", 0), round(worker.memory_info().rss / 2**20, 2)
                )
                return response

            request("gene", "genes/SGCB")
            data = "index,value\n" + "".join(f"{i},{i % 97}\n" for i in range(10000))
            preview = request(
                "validate_csv",
                "datasets/preview",
                "POST",
                files={"file": ("fixture.csv", data.encode(), "text/csv")},
            ).json()
            meta = request(
                "import_csv",
                "datasets/import",
                "POST",
                json={
                    "token": preview["token"],
                    "name": "Software test fixture",
                    "license": "MIT",
                    "source": "Generated integer series, non-biological",
                },
            ).json()
            key = meta["id"]
            request("table_page", f"datasets/{key}/rows?limit=50&sort=value")
            request(
                "summary", "statistics/summary", "POST", json=dict(dataset_id=key, columns=["value"])
            )
            draft = request(
                "draft",
                "experiments",
                "POST",
                json=dict(
                    name="Test summary", kind="summary", params=dict(dataset_id=key, columns=["value"])
                ),
            ).json()
            uid = draft["id"]
            request("enqueue", f"experiments/{uid}/run", "POST")
            for _ in range(300):
                if client.get("experiments/" + uid).json()["status"] == "completed":
                    break
                time.sleep(0.05)
            else:
                raise RuntimeError("Job failed")
            request("report_pdf", f"reports/{uid}?format=pdf")
        return dict(
            system=platform.system(),
            architecture=platform.machine(),
            python=platform.python_version(),
            fixture="10,000 integer pairs. Software only.",
            samples=samples,
        )
    finally:
        proc.terminate()
        proc.wait(timeout=20)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as sandbox:
        print(json.dumps(measure(sandbox), indent=2))
