import pytest

from myobench.catalog import builtins, review
from myobench.evaluation import compare, evaluate
from myobench.schema import Config
from myobench.verification import critic, reference, safety


@pytest.mark.parametrize("key", builtins)
def test_reference(key):
    r = builtins[key]
    c = Config(dataset_ids=[key])
    out = evaluate(r, c)
    assert not safety(r, reference(r, review(r)), out, critic(r, c))["veto"]
    if key == "kenjo":
        assert out["summary"]["complete_counts"] == 0
    if key == "marina":
        assert out["summary"]["reproducibility"] is None
    if key == "sgcb-r4":
        assert out["summary"]["matches"] == 12
        out["rows"][0]["ci"] = None
        assert safety(r, reference(r, review(r)), out, critic(r, c))["veto"]


def test_block():
    assert compare(builtins["sgcb-r4"], builtins["embark"])["blocked_by"]


def test_model_guard():
    r = builtins["sgcb-r4"].model_copy(deep=True)
    r.rows[0].prediction = 0.5
    assert not evaluate(r, Config(dataset_ids=[r.id]))["model"]


def test_published_decisions():
    from myobench.schema import Row

    r = builtins["marina"].model_copy(deep=True)
    r.holdout = r.independent = True
    r.rows = [
        Row(label="a", n=4, events=3, predicted_class=True),
        Row(label="b", n=4, events=1, predicted_class=False),
    ]
    r.reported_metrics = {"accuracy": 0.75, "f1": 0.76, "mae": 0}
    checks = evaluate(r, Config(dataset_ids=[r.id]))["metric_checks"]
    assert checks["accuracy"]["status"] == "Verified"
    assert checks["f1"]["status"] == "Reproduction mismatch"
    assert checks["mae"]["status"] == "Insufficient data"


def test_compatible():
    a = builtins["sgcb-r4"].model_copy(deep=True)
    b = a.model_copy(deep=True)
    a.independent = b.independent = True
    a.source_meta = dict(species="fixture", design="fixture", normalization="none", population_id="one")
    b.source_meta = a.source_meta | {"population_id": "two"}
    b.source = "https://pubmed.ncbi.nlm.nih.gov/39385046/"
    same = compare(a, b)
    assert not same["blocked_by"]
    assert all(x["risk_difference"] == 0 and not x["flag"] for x in same["tests"])
    b.source_meta["population_id"] = "one"
    assert compare(a, b)["blocked_by"]


def test_reported_interval():
    from myobench.schema import Row

    report = builtins["marina"].model_copy(deep=True)
    report.rows = [
        Row(
            label="Nonbiological test",
            n=10,
            events=5,
            lower=23.7,
            upper=76.3,
            level=0.95,
            interval="wilson",
        )
    ]
    output = evaluate(report, Config(dataset_ids=[report.id]))
    assert output["rows"][0]["interval_match"]
    assert output["rows"][0]["reported_ci"] == [23.7, 76.3]
    assert (
        evaluate(report, Config(dataset_ids=[report.id], method="exact"))["rows"][0]["interval_match"]
        is None
    )
