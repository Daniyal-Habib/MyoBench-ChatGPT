"""Reference checks for continuous summaries and bibliographic counts."""

import json
import time
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from statsmodels.stats.weightstats import _tconfint_generic
from typer.testing import CliRunner

from myobench import catalog
from myobench.api import app
from myobench.cli import app as cli
from myobench.exports import render
from myobench.public_data import coverage, publication_data
from myobench.schema import ClinicalReport, ClinicalRow
from myobench.service import call
from scripts.verify_public import counts


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))


def test_mendell_outcomes():
    result = call("reproduce", report_id="sgcb-outcomes")
    assert "mean" not in call("quality", dataset_id="sgcb-outcomes")["columns"]["estimate"]
    assert len(result["rows"]) == 38
    assert all(x["calculated_ci"] is None and x["sem"] is None for x in result["rows"])
    estimated = call("reproduce", report_id="sgcb-outcomes", assume_normal=True, level=0.9)
    rows = {(x["label"], x["group"], x["visit"]): x for x in estimated["rows"]}
    r = rows["NSAD", "Cohort 1", "Year 1"]
    assert (r["estimate"], r["sd"], r["n"], r["unit"]) == (5.7, 1.5, 3, "points")
    assert r["calculated_ci"] == pytest.approx(
        _tconfint_generic(5.7, 1.5 / (3**0.5), 2, 0.1, "two-sided")
    )
    assert rows["NSAD", "Cohort 2", "Year 2"]["n"] == 2
    assert rows["NSAD", "Cohort 2", "Year 2"]["calculated_ci"] is None
    assert rows["Serum CK", "Cohort 2", "Year 2"]["n"] is None
    assert rows["Serum CK", "Cohort 1", "Day 60"]["estimate"] == -92.4
    assert rows["SGCB protein", "Cohort 1", "Day 60"]["estimate"] == 36.2
    assert all(r["reported_ci"] is None for r in rows.values())


def test_dmd_biopsy_counts_and_printed_zero():
    a, b = call("reproduce", report_id="embark-expression", assume_normal=True)["rows"]
    assert (a["estimate"], a["n"], b["n"]) == (34.29, 17, 14)
    assert b["sd"] == b["estimate"] == 0 and b["calculated_ci"] is None
    assert a["calculated_ci"] and a["reported_ci"] is None


def test_fortify_limits():
    r = call("reproduce", report_id="fortify", level=0.9, assume_normal=True)
    assert r["summary"]["reported_intervals"] == 7
    assert all(
        x["n"] is None and x["calculated_ci"] is None and x["contains_estimate"] for x in r["rows"]
    )
    ck = r["rows"][2]
    assert ck["level"] == 0.99 and ck["unit"] == "U/L" and ck["estimate"] == -2055.6
    assert ck["reported_width"] == pytest.approx(1512.3)
    assert r["rows"][5]["level"] == 0.95
    assert "events" not in ck and "reproduced" not in ck


@pytest.mark.parametrize(
    "patch",
    [
        {"sd": 1.0},
        {"lower": 100.0},
        {"n": 0},
        {"estimate": float("inf")},
        {"level": None},
        {"unit": "s"},
    ],
)
def test_clinical_constraints(patch):
    row = catalog.clinical["fortify"].rows[5].model_dump()
    with pytest.raises(ValidationError):
        ClinicalRow.model_validate(row | patch)


def test_no_pooled_or_ranked_clinical_data():
    ids = ["sgcb-r4", "sgcb-outcomes", "fortify"]
    r = call("compare", report_ids=ids)
    assert len(r["checks"]) == 3 and all(c["blocked_by"] and not c["tests"] for c in r["checks"])
    with pytest.raises(ValueError):
        call("summary", dataset_id=ids[1], columns=["estimate"])
    with pytest.raises(ValueError):
        call("pareto", report_ids=ids)
    data = catalog.clinical["fortify"].model_dump()
    data["rows"].append(data["rows"][0])
    with pytest.raises(ValidationError):
        ClinicalReport.model_validate(data)


def test_coverage_and_omission():
    source, rows = publication_data()
    data = coverage()
    assert source["records"] == 19797 and len(rows) == 42
    assert data["attributed"] == 19528 and data["undated_records"] == 500
    assert sum(c["records"] for c in data["cards"]) == 19028
    assert sum(c["publications"] for c in data["cards"]) == 41
    assert all(set(r) == {"pmid", "year", "records"} for r in rows)
    for c in data["cards"]:
        counts = [x["records"] for x in rows if str(x["year"]) == c["id"]]
        assert c["largest_share"] == pytest.approx(max(counts) / sum(counts))
        if len(counts) > 1:
            residuals = [sum(counts[:i] + counts[i + 1 :]) for i in range(len(counts))]
            assert (min(residuals), max(residuals)) == (c["remaining_min"], c["remaining_max"])
        else:
            assert c["remaining_min"] is c["remaining_max"] is None


def test_public_objectives_and_stats():
    d = catalog.PUBLIC_ID
    result = call("pareto", report_ids=[d], dimensions=["records", "largest_share"])
    assert result["directions"] == {"records": "max", "largest_share": "min"}
    x = call("summary", dataset_id=d, columns=["records"], independent=True)["columns"]["records"]
    assert x["sum"] == 19528 and x["sem"] is None
    with pytest.raises(ValueError):
        call("confidence", dataset_id=d, columns=["records"], independent=True)
    with pytest.raises(ValueError):
        call("pareto", report_ids=[d, "marina"], dimensions=["records"])
    with pytest.raises(ValueError):
        call("pareto", report_ids=[d], dimensions=["completeness"])
    with pytest.raises(ValueError):
        counts(b"unverified,CSV")


def test_transcript_checks(monkeypatch):
    rows = call("rows", dataset_id=catalog.AUDIT_ID)["rows"]
    assert len(rows) == 13 and all(x["difference_nt"] == 0 for x in rows)
    invalid = deepcopy(catalog.measurements["length-sgcb"])
    invalid[0]["start"] += 1
    monkeypatch.setitem(catalog.measurements, "length-sgcb", invalid)
    with pytest.raises(ValueError, match="exon"):
        call("audit", dataset_id="length-sgcb")


@pytest.mark.parametrize(
    "kind,params",
    [
        ("reproduce", {"report_id": "fortify"}),
        ("reproduce", {"report_id": "sgcb-outcomes", "assume_normal": True}),
        ("pareto", {"report_ids": ["lnpdb-coverage"], "dimensions": ["records", "largest_share"]}),
    ],
)
def test_saved_results_and_exports(kind, params):
    draft = call("create", kind=kind, params=params, name="Review")
    uid = draft["id"]
    call("run", experiment_id=uid)
    for _ in range(180):
        r = call("experiment", experiment_id=uid)
        if r["status"] not in ("running", "queued"):
            break
        time.sleep(0.03)
    assert r["status"] == "completed"
    assert r["output_hash"] == catalog.digest(call(kind, **params))
    assert r["inputs"][0]["sha256"]
    assert render(r, "pdf").startswith(b"%PDF")
    assert render(r, "csv") and render(r, "md")
    if kind == "reproduce":
        html = render(r, "html").decode()
        assert "Aggregate measurements (%)" not in html
        assert ("Published CI" in html) == (params["report_id"] == "fortify")
        assert ("Calculated t CI" in html) == bool(params.get("assume_normal"))
    assert json.loads(render(r, "json"))["result"] == r["result"]


def test_interfaces_share_calculations():
    with TestClient(app, base_url="http://127.0.0.1:8000") as http:
        res = (
            http.post("/api/v1/benchmarks/reproduce", json={"report_id": "fortify"})
            .raise_for_status()
            .json()
        )
        assert res == call("reproduce", report_id="fortify")
        reply = CliRunner().invoke(cli, ["--json", "benchmarks", "reproduce", "fortify"])
        assert reply.exit_code == 0 and json.loads(reply.stdout) == res
        assert http.get("/api/v1/datasets/lnpdb-coverage/rows").json()["total"] == 42
