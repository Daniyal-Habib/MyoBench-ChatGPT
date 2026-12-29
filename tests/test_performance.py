import importlib.util

import pytest

from myobench.performance import profile, profiles
from myobench.schema import Profile


@pytest.mark.skipif(importlib.util.find_spec("torch") is None, reason="Optional torch extra")
@pytest.mark.parametrize("device", ["cpu", "mps"])
def test_profile(device, monkeypatch, tmp_path):
    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))
    x = profile(Profile(device=device, repetitions=3))
    assert profiles()[0] == x and x["throughput"] > 0 and x["identical_repeats"]
    assert x["device"] == ("mps" if device == "mps" and x["mps_available"] else "cpu")
    assert x["max_abs_error"] < 1e-5
    print(x["device"], x["max_abs_error"], x["peak_mb"])
