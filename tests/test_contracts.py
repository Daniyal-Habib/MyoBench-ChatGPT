"""Shared contract invariants and non-biological validation cases."""

import pytest
from myobench.contracts import ExperimentRequest, ParetoRequest, StatsRequest


def test_savable_requests() -> None:
    request = StatsRequest(dataset_id="fixture", columns=["x"])
    saved = ExperimentRequest(name="Check", kind="summary", params=request.model_dump())
    assert saved.params["dataset_id"] == "fixture"
    with pytest.raises(ValueError):
        ExperimentRequest(name="Check", kind="summary", params={"unexpected": 0})


def test_pareto_objectives() -> None:
    assert ParetoRequest(report_ids=["a", "b"]).dimensions[0] == "completeness"
    with pytest.raises(ValueError):
        ParetoRequest(report_ids=["a", "b"], dimensions=["outcome"])
