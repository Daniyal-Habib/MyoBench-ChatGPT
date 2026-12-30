"""Launcher portability and device selection with and without accelerator support."""

import importlib.util
import json
import os
import socket
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from myobench import performance
from scripts import run


@pytest.mark.parametrize(
    "requested,cuda,mps,expected",
    [
        ("auto", True, True, "cuda"),
        ("auto", True, False, "cuda"),
        ("auto", False, True, "mps"),
        ("auto", False, False, "cpu"),
        ("cpu", True, True, "cpu"),
        ("cuda", False, True, "cpu"),
        ("mps", True, False, "cpu"),
        ("cuda", True, False, "cuda"),
        ("mps", True, True, "mps"),
    ],
)
def test_device_priority(requested, cuda, mps, expected):
    assert performance.select_device(requested, cuda_available=cuda, mps_available=mps) == expected


def test_missing_or_broken_backend():
    torch = SimpleNamespace(
        cuda=SimpleNamespace(is_available=Mock(side_effect=RuntimeError)),
        backends=SimpleNamespace(),
    )
    auto = performance._detect(torch)
    assert auto["device"] == "cpu" and auto["fallback_reason"] == "No available accelerator"
    assert performance._detect(torch, "cuda")["fallback_reason"] == "CUDA unavailable"
    assert performance._detect(torch, "mps")["fallback_reason"] == "MPS unavailable"
    assert performance._detect(torch, "cpu")["fallback_reason"] is None
    with pytest.raises(ValueError, match="Unsupported"):
        performance._detect(torch, "unknown")


@pytest.mark.parametrize("installed", [True, False])
def test_failed_probe_caches_cpu_without_sharing_mutable_state(installed, monkeypatch):
    probe = Mock(side_effect=subprocess.TimeoutExpired("probe", 20))
    monkeypatch.setattr(importlib.util, "find_spec", lambda _: object() if installed else None)
    monkeypatch.setattr(subprocess, "run", probe)
    performance._probe.cache_clear()
    try:
        initial = performance.compute_info()
        initial["device"] = "cuda"
        actual = performance.compute_info()
        assert actual["device"] == "cpu" and not actual["torch_available"]
        assert ("check failed" if installed else "not installed") in actual["fallback_reason"]
        assert probe.call_count == int(installed)
    finally:
        performance._probe.cache_clear()


@pytest.mark.skipif(importlib.util.find_spec("torch") is None, reason="Optional Torch profiler")
def test_failed_accelerator_restarts_measurement_on_cpu():
    # Keep Torch and its process-wide thread and determinism settings isolated.
    program = """
import json
from unittest.mock import patch
import torch
from myobench.performance import compute
from myobench.schema import Profile

tensor = torch.tensor
def fail_cuda(*args, **kwargs):
    if kwargs.get("device") == "cuda":
        raise RuntimeError("Simulated device failure")
    return tensor(*args, **kwargs)

with patch.object(torch.cuda, "is_available", return_value=True), patch.object(torch, "tensor", fail_cuda):
    print(json.dumps(compute(Profile(device="cuda", repetitions=2))))
"""
    result = json.loads(subprocess.check_output([sys.executable, "-c", program], timeout=60))
    assert result["cuda_available"] and result["device"] == "cpu"
    assert result["fallback_reason"] == "CUDA execution failed (RuntimeError)"
    assert result["gpu_memory_bytes"] is None and len(result["latencies_ms"]) == 2
    assert result["max_abs_error"] < 1e-5 and result["identical_repeats"]


@pytest.mark.parametrize("value", ["", "-1", "1023", "65536", "1.2", " 8123", "８１２３"])
def test_invalid_port(value):
    with pytest.raises(ValueError, match="MYOBENCH_PORT"):
        run.parse_port(value)


def test_valid_ports_and_loopback_collision():
    assert run.parse_port("1024") == 1024 and run.parse_port("65535") == 65535
    assert run.HOST == "127.0.0.1"
    with socket.socket() as server:
        server.bind((run.HOST, 0))
        server.listen()
        port = server.getsockname()[1]
        with pytest.raises(RuntimeError, match="MYOBENCH_PORT"):
            run.check_port(port)


def test_shutdown_removes_only_recognized_marker_for_requested_port(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "LOCAL", tmp_path)
    marker = run.marker_for(8123)
    other = run.marker_for(8124)
    marker.write_text("other 123")
    other.write_text("myobench 234")
    with pytest.raises(RuntimeError, match="No active"):
        run.stop(8123)
    assert marker.read_text() == "other 123"
    marker.write_text("myobench 123")
    run.stop(8123)
    assert not marker.exists() and other.read_text() == "myobench 234"


@pytest.mark.parametrize("windows", [False, True])
def test_launcher_honors_profile_and_platform_paths(tmp_path, windows, monkeypatch):
    root = tmp_path / "checkout with spaces"
    web = root / "web"
    web.mkdir(parents=True)
    monkeypatch.setattr(run, "WINDOWS", windows)
    monkeypatch.setattr(run, "WEB", web)
    monkeypatch.setattr(run, "LOCAL", root / ".local")
    monkeypatch.setattr(run, "TOOLS", root / ".tools")
    monkeypatch.setenv("MYOBENCH_PROFILE", "1")
    bin_dir = "Scripts" if windows else "bin"
    uv = run.TOOLS / bin_dir / ("uv.exe" if windows else "uv")
    uv.parent.mkdir(parents=True)
    uv.touch()
    python = run.python_path(root / ".venv", windows)
    assert python == root / ".venv" / bin_dir / ("python.exe" if windows else "python")
    execute = Mock()
    monkeypatch.setattr(subprocess, "run", execute)
    npm = "npm.cmd" if windows else "npm"
    run.setup(python, npm)
    assert execute.call_args_list[0].args[0] == [str(uv), "sync", "--frozen", "--extra", "profile"]
    assert execute.call_args_list[1].args[0][0] == str(python)
    assert execute.call_args.args[0][:2] == [npm, "ci"]
    assert execute.call_args.kwargs["cwd"] == web
    assert (run.LOCAL / "npm.stamp").is_file()


def test_build_tracks_nested_components_and_static_assets(tmp_path, monkeypatch):
    web = tmp_path / "web"
    monkeypatch.setattr(run, "WEB", web)
    monkeypatch.setattr(run, "LOCAL", tmp_path)
    old, current, new = 1_700_000_000, 1_710_000_000, 1_720_000_000
    nested = web / "app/components/demo/view.tsx"
    asset = web / "public/logo.svg"
    for path in [
        tmp_path / "npm.stamp",
        nested,
        asset,
        web / "next.config.ts",
        web / "postcss.config.mjs",
        web / "tsconfig.json",
    ]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    for path in tmp_path.rglob("*"):
        os.utime(path, (old, old))
    assert run.needs_build()
    output = web / "out/index.html"
    output.parent.mkdir()
    output.touch()
    os.utime(output, (current, current))
    assert not run.needs_build()
    for path in [nested, asset, tmp_path / "npm.stamp"]:
        os.utime(path, (new, new))
        assert run.needs_build()
        os.utime(path, (old, old))
