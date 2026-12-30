"""Non-biological profiling in a separate, monitored process."""

import importlib.util
import json
import os
import subprocess
import sys
import time
import uuid
from functools import cache
from threading import Lock
from typing import Any, Literal, TypedDict

import psutil

from . import storage as st
from .catalog import digest, dump
from .schema import Profile


Device = Literal["cpu", "mps", "cuda"]


class ComputeInfo(TypedDict):
    device: Device
    cuda_available: bool
    mps_available: bool
    torch_available: bool
    fallback_reason: str | None


def select_device(requested: str, *, cuda_available: bool, mps_available: bool) -> Device:
    """Auto prefers CUDA then MPS. Unavailable explicit choices always use CPU."""
    if requested not in {"auto", "cuda", "mps", "cpu"}:
        raise ValueError("Unsupported compute device")
    if requested in {"auto", "cuda"} and cuda_available:
        return "cuda"
    if requested in {"auto", "mps"} and mps_available:
        return "mps"
    return "cpu"


def _detect(torch: Any, requested: str = "auto") -> ComputeInfo:
    def available(backend: Any) -> bool:
        try:
            return bool(backend.is_available())
        except (AttributeError, OSError, RuntimeError, AssertionError):
            return False

    cuda = available(getattr(torch, "cuda", None))
    mps = available(getattr(torch.backends, "mps", None))
    selected = select_device(requested, cuda_available=cuda, mps_available=mps)
    reason = None
    if selected == "cpu" and requested != "cpu":
        reason = (
            "No available accelerator" if requested == "auto" else f"{requested.upper()} unavailable"
        )
    return ComputeInfo(
        device=selected,
        cuda_available=cuda,
        mps_available=mps,
        torch_available=True,
        fallback_reason=reason,
    )


_probe_lock = Lock()


@cache
def _probe() -> ComputeInfo:
    """Keep Torch and accelerator contexts outside the long-lived API worker."""
    reason = "Optional PyTorch profiler is not installed"
    if importlib.util.find_spec("torch") is not None:
        try:
            result = subprocess.run(
                [sys.executable, "-m", "myobench.performance", "--probe"],
                check=True,
                capture_output=True,
                timeout=20,
            )
            return json.loads(result.stdout)
        except (OSError, ValueError, subprocess.SubprocessError):
            reason = "PyTorch capability check failed"
    return ComputeInfo(
        device="cpu",
        cuda_available=False,
        mps_available=False,
        torch_available=False,
        fallback_reason=reason,
    )


def compute_info() -> ComputeInfo:
    """Detect available software profiling backends once per process."""
    with _probe_lock:
        return _probe().copy()


def compute(cfg: Profile) -> dict:
    import numpy as np
    import torch
    from sklearn.datasets import load_digits
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from threadpoolctl import threadpool_limits

    from .statistics import calibration, interval

    torch.set_num_threads(cfg.threads)
    torch.manual_seed(0)
    torch.use_deterministic_algorithms(True)
    info = _detect(torch, cfg.device)
    torch.set_float32_matmul_precision("highest")
    X, y = load_digits(n_class=2, return_X_y=True)
    train, test, labels, truth = train_test_split(X / 16, y, stratify=y, random_state=42, test_size=0.25)
    with threadpool_limits(limits=cfg.threads):
        clf = LogisticRegression(random_state=0, max_iter=500).fit(train, labels)
    ref = clf.predict_proba(test)[:, 1]

    def evaluate(device: Device) -> tuple[np.ndarray, list[float], int | None]:
        x, w, b = [
            torch.tensor(t, dtype=torch.float32, device=device)
            for t in [test, clf.coef_.T, clf.intercept_]
        ]

        def batch() -> np.ndarray:
            return (
                torch.cat([torch.sigmoid(chunk @ w + b) for chunk in x.split(cfg.batch)])
                .cpu()
                .numpy()
                .reshape(-1)
            )

        first = batch()
        times = []
        for _ in range(cfg.repetitions):
            t = time.perf_counter_ns()
            out = batch()
            times.append((time.perf_counter_ns() - t) / 1e6)
            if not np.array_equal(first, out):
                raise ValueError("Nondeterministic output")
        allocated = None
        if device == "mps":
            allocated = torch.mps.current_allocated_memory()
        elif device == "cuda":
            allocated = torch.cuda.memory_allocated()
        return first, times, allocated

    try:
        first, times, allocated = evaluate(info["device"])
    except (RuntimeError, OSError, AssertionError) as exc:
        if info["device"] == "cpu":
            raise
        # Retry the whole measurement, never mix timings from different devices.
        info["fallback_reason"] = f"{info['device'].upper()} execution failed ({type(exc).__name__})"
        info["device"] = "cpu"
        first, times, allocated = evaluate("cpu")
    correct = int(((first >= 0.5) == truth).sum())
    return dict(
        dataset="sklearn digits 0 and 1",
        input_sha256=digest([X.tolist(), y.tolist()]),
        method="Stratified 75/25 split, seed 42. sklearn logistic regression, Torch sigmoid. One warmup.",
        **info,
        torch_seed=0,
        precision="float32",
        cpu_reference="sklearn float64",
        max_abs_error=float(np.max(np.abs(first - ref))),
        identical_repeats=True,
        latencies_ms=times,
        latency_ms=float(np.median(times)),
        throughput=len(test) * 1000 / float(np.mean(times)),
        accuracy=correct / len(test),
        accuracy_wilson_95_percent=interval(correct, len(test), 0.95, "wilson"),
        calibration=calibration(truth.tolist(), [1] * len(test), first.tolist()),
        test_count=len(test),
        gpu_utilization=None,
        gpu_memory_bytes=allocated,
    )


def profile(cfg: Profile) -> dict:
    if importlib.util.find_spec("torch") is None:
        raise ValueError("Install the optional PyTorch profiler with MYOBENCH_PROFILE=1")
    st.init()
    start = time.monotonic()
    proc = subprocess.Popen(
        [sys.executable, "-m", "myobench.performance", cfg.model_dump_json()],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=os.environ | {"CUBLAS_WORKSPACE_CONFIG": ":4096:8", "PYTHONUTF8": "1"},
        encoding="utf-8",
    )
    process = psutil.Process(proc.pid)
    peak = cpu = 0
    try:
        while proc.poll() is None:
            try:
                peak = max(peak, process.memory_info().rss)
                t = process.cpu_times()
                cpu = max(cpu, t.user + t.system)
            except psutil.NoSuchProcess:
                break
            if peak > cfg.memory_mb * 1024**2:
                raise ValueError("Profiler RSS limit exceeded")
            if time.monotonic() - start > cfg.seconds:
                raise ValueError("Profiler time limit exceeded")
            time.sleep(0.015)
        stdout, stderr = proc.communicate(timeout=2)
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
    if proc.returncode:
        raise ValueError("Profiler failed: " + stderr[-500:])
    elapsed = time.monotonic() - start
    data = json.loads(stdout) | dict(
        id=str(uuid.uuid4()),
        timestamp=st.now(),
        config=cfg.model_dump(),
        elapsed=elapsed,
        peak_mb=peak / 1024**2,
        cpu_percent=cpu * 100 / elapsed,
        environment=st.environment(),
    )
    with st.db() as c:
        c.execute("INSERT INTO profiles VALUES(?,?)", (data["id"], dump(data)))
    return data


def profiles() -> list[dict]:
    st.init()
    with st.db() as c:
        return [
            json.loads(x[0]) for x in c.execute("SELECT data FROM profiles ORDER BY rowid DESC LIMIT 50")
        ]


if __name__ == "__main__":
    if sys.argv[1] == "--probe":
        import torch

        print(dump(_detect(torch)))
    else:
        print(dump(compute(Profile.model_validate_json(sys.argv[1]))))
