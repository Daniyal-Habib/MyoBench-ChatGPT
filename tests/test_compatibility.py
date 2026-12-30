"""Freeze the v0.2.0 checkout's report objects, calculations and public entry points."""

import asyncio
import csv
import io
import json
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from myobench.api import app
from myobench.catalog import digest, studies, verified
from myobench.cli import app as cli
from myobench.mcp_server import analyze_benchmark_reliability, get_dataset_quality, mcp
from myobench.service import call

BASELINE = json.loads((Path(__file__).parent / "fixtures/v0.2.0.json").read_bytes())


@pytest.fixture(autouse=True)
def isolate(monkeypatch, tmp_path):
    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))


@pytest.mark.parametrize("key", BASELINE["reports"])
def test_frozen_report(key):
    original = BASELINE["reports"][key]
    raw = next(x for x in json.loads(verified("reports.json")) if x["id"] == key)
    assert digest(raw) == original["raw"]
    assert digest(studies()[key].model_dump()) == original["input"]
    result = call("reproduce", report_id=key)
    assert result["sha256"] == original["input"]
    if sys.platform == "darwin" or result.get("kind") == "clinical":
        assert digest(result) == original["output"]
    else:
        # SciPy quantiles depend on libm. Compare only these limits numerically and
        # require the exact original hash for every other field, including all flags.
        intervals = json.loads((Path(__file__).parent / "fixtures/v0.2.0-intervals.json").read_bytes())
        reference = deepcopy(result)
        for row in reference["rows"]:
            if row["ci"] is None:
                continue
            expected = intervals[f"{row['events']}/{row['n']}"]
            for name, bounds in zip(("ci", "sensitivity"), expected, strict=True):
                assert row[name] == pytest.approx(bounds, abs=1e-12, rel=0)
                row[name] = bounds
        assert digest(reference) == original["output"]
        assert digest(result) == digest(call("reproduce", report_id=key))


def test_v2_routes_and_mcp_contracts():
    routes = app.openapi()["paths"]
    for path, methods in BASELINE["paths"].items():
        assert set(methods) <= routes[path].keys()
    tools = asyncio.run(mcp.list_tools())
    assert {t.name: t.inputSchema for t in tools} == BASELINE["tools"]
    assert all(t.annotations.readOnlyHint for t in tools)


def test_read_only_clinical_summary():
    expected = call("reproduce", report_id="fortify")
    result = analyze_benchmark_reliability("fortify")
    assert result["endpoints"] == expected["rows"]
    cli_result = CliRunner().invoke(cli, ["--json", "benchmarks", "reliability", "fortify"])
    assert cli_result.exit_code == 0
    assert json.loads(cli_result.stdout) == result


def test_quality_exports_across_clients(tmp_path):
    raw = b"event,observed,group\n1,4,alpha\n,3,beta\n0,2,beta\n"
    file = tmp_path / "fixture.csv"
    file.write_bytes(raw)
    runner = CliRunner()
    args = [
        "--json",
        "datasets",
        "import",
        str(file),
        "--source",
        "=fixture",
        "--license",
        "Test",
        "--mapping",
        '{"observed":"total"}',
        "--roles",
        '{"denominator":"total","metric":"event"}',
        "--preset",
        "counts",
    ]
    imported = runner.invoke(cli, args)
    assert imported.exit_code == 0, imported.output
    key = json.loads(imported.stdout)["id"]
    quality = get_dataset_quality(key)
    assert quality["columns"]["event"]["missing_percent"] == pytest.approx(100 / 3)
    assert quality["roles"] == {"denominator": "total", "metric": "event"}
    with TestClient(app, base_url="http://127.0.0.1") as http:
        url = f"/api/v1/datasets/{key}/quality/export"
        assert http.get(url + "?format=json").json() == quality
        assert http.get(url + "?format=html").status_code == 422
        response = http.get(url)
        assert "attachment" in response.headers["Content-Disposition"]
        rows = {r["column"]: r for r in csv.DictReader(io.StringIO(response.text))}
        assert rows["event"]["missing"] == "1" and rows["total"]["role"] == "denominator"
        assert rows["event"]["source"] == "'=fixture" and rows["event"]["sha256"] == quality["sha256"]
        path = tmp_path / "audit.csv"
        export = ["--json", "datasets", "quality", key, "--format", "csv", "--output", str(path)]
        assert runner.invoke(cli, export).exit_code == 0
        assert runner.invoke(cli, export).exit_code != 0
        assert path.read_bytes() == response.content


def test_mapped_intervals_never_become_observations():
    data = b"value,low,high,n,scale\n1,0,2,4,s\n2,1,3,5,s\n3,2,4,5,s"
    stage = call("preview", filename="example.csv", data=data)
    meta = call(
        "import",
        token=stage["token"],
        name="Example",
        source="Fixture",
        license="Test",
        preset="estimate_ci",
        roles={"metric": "value", "lower": "low", "upper": "high", "denominator": "n", "unit": "scale"},
    )
    params = dict(dataset_id=meta["id"], columns=["value"], independent=True)
    result = call("summary", **params)
    assert result["columns"]["value"]["sem"] is None
    assert result["units"]["value"] == "s"
    with pytest.raises(ValueError, match="aggregate"):
        call("confidence", **params)
    with pytest.raises(ValueError, match="event count"):
        call("confidence", dataset_id=meta["id"], columns=["value", "n"], method="wilson")


@pytest.mark.parametrize("events", [-1, 1.2, 4])
def test_explicit_count_role_checks_event_totals(events):
    stage = call("preview", filename="counts.csv", data=f"events,total\n{events},3".encode())
    with pytest.raises(ValueError, match=r"event count.*rows \[1\]"):
        call(
            "import",
            token=stage["token"],
            name="Example",
            source="Fixture",
            license="Test",
            preset="counts",
            roles={"metric": "events", "denominator": "total"},
        )
