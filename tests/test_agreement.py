"""Check source facts, descriptive-only case series, and paired arithmetic on software fixtures."""

import json
import math
import time

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from typer.testing import CliRunner

from myobench.api import app
from myobench.catalog import ROOT, genes, studies
from myobench.cli import app as cli
from myobench.exports import render
from myobench.sample import grid_counts
from myobench.schema import ClinicalReport
from myobench.service import call


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))


def test_registry_coverage():
    assert {r.gene for r in studies().values()} == set(genes)


@pytest.mark.parametrize("gene,value", [("SGCA", 9166), ("SGCD", 5708)])
def test_serum_summary(gene, value):
    result = call("reproduce", report_id=gene.lower() + "-ck", assume_normal=True)
    source = result["source"]
    assert source["source_meta"]["pmid"] == "42036705" and source["gene"] == gene
    assert source["license"] == "CC-BY-NC-ND-4.0"
    (row,) = result["rows"]
    assert (row["estimate"], row["unit"], row["statistic"]) == (value, "IU/L", "mean")
    assert row["sd"] is row["n"] is row["reported_ci"] is row["calculated_ci"] is None


@pytest.mark.parametrize(
    "gene,total,counts",
    [("COL6A1", 64, [17, 30, 10]), ("COL6A2", 18, [9, 6, 2]), ("COL6A3", 21, [6, 5, 7])],
)
def test_case_series(gene, total, counts):
    key = gene.lower() + "-phenotypes"
    result = call("reproduce", report_id=key)
    source = result["source"]
    assert source["source_meta"]["pmid"] == "24038877" and source["gene"] == gene
    assert source["license"] == "Facts-only"
    assert [row["estimate"] for row in result["rows"]] == counts
    for row in result["rows"]:
        assert (row["n"], row["unit"], row["statistic"]) == (total, "cases", "count")
        assert row["reported_ci"] is row["calculated_ci"] is row["sem"] is None
        assert row["missing"] == [] and "events" not in row
    with pytest.raises(ValueError, match="case series"):
        call("reproduce", report_id=key, assume_normal=True)
    (check,) = call("compare", report_ids=[key, "sgca-ck"])["checks"]
    assert check["blocked_by"] and not check["tests"]


@pytest.mark.parametrize(
    "change",
    [
        {"unit": "%"},
        {"sd": 1.0},
        {"estimate": 1.25},
        {"n": 63},
        {"estimate": 64.0},
        {"estimate": -1.0},
        {"statistic": "mean"},
    ],
)
def test_impossible_or_incompatible_counts(change):
    source = call("study", report_id="col6a1-phenotypes")
    source["rows"][0].update(change)
    with pytest.raises(ValidationError):
        ClinicalReport.model_validate(source)


def upload(data, category="Model evaluation"):
    token = call("preview", data=data, filename="fixture.csv")["token"]
    return call(
        "import",
        token=token,
        name="Fixture",
        source="Numerical test",
        license="MIT",
        category=category,
        units={"observed": "cells", "predicted": "cells"},
    )


def config(meta):
    return dict(
        dataset_id=meta["id"],
        observed="observed",
        predicted="predicted",
        unit="cells",
        endpoint="Geometry",
        locator="Fixture",
        confirmed=True,
    )


def test_demo_download_import_check_and_save():
    with TestClient(app, base_url="http://127.0.0.1:8000") as api:
        response = api.get("/api/v1/examples/grid-counts.csv")
        assert response.content == grid_counts() == (ROOT / "examples/grid-counts.csv").read_bytes()
        assert "attachment" in response.headers["content-disposition"]
        token = api.post(
            "/api/v1/datasets/preview", files={"file": ("demo.csv", response.content)}
        ).json()["token"]
        meta = api.post(
            "/api/v1/datasets/import",
            json=dict(
                token=token,
                name="Grid",
                source="Example",
                license="MIT",
                roles={"metric": "observed", "group": "group", "unit": "unit"},
                units={"observed": "cells", "predicted": "cells"},
            ),
        ).json()
        assert meta["category"] == "Software demo" and meta["row_count"] == 12
        assert call("summary", dataset_id=meta["id"], columns=["observed"])["columns"]["observed"][
            "histogram"
        ]
        params = config(meta) | {"confirmed": False}
        result = api.post("/api/v1/statistics/model-audit", json=params).json()
        assert result["n"] == result["within_twofold"] == 12
        assert result["classification"] == "Non-biological software demonstration"
        assert result["sha256"] == meta["sha256"]
        eid = call("create", name="Demo", kind="model_audit", params=params)["id"]
        call("run", experiment_id=eid)
        for _ in range(250):
            saved = call("experiment", experiment_id=eid)
            if saved["status"] not in {"running", "queued"}:
                break
            time.sleep(0.04)
        assert saved["status"] == "completed", saved["error"]
        assert saved["result"] == result
        assert b"AAFE" in render(saved, "csv")
        assert render(saved, "pdf").startswith(b"%PDF")


PAIRS = b"observed,predicted\n2,1\n4,4\n6,12\n"


def test_hand_calculated_fixed_pairs():
    args = config(upload(PAIRS))
    result = call("model_audit", **args)
    assert result["afe"] == pytest.approx(1.0)
    assert result["aafe"] == pytest.approx(4 ** (1 / 3))
    assert result["within_twofold"] == result["n"] == 3
    assert result["mae"] == pytest.approx(7 / 3)
    assert result["rmse"] == pytest.approx(math.sqrt(37 / 3))
    assert result["leave_one_out_aafe"] == pytest.approx([math.sqrt(2), 2])
    assert [p["residual"] for p in result["pairs"]] == [-1, 0, 6]
    assert call("model_audit", **args) == result
    output = CliRunner().invoke(
        cli,
        [
            "--json",
            "stats",
            "model-audit",
            args["dataset_id"],
            "observed",
            "predicted",
            "--unit",
            "cells",
            "--endpoint",
            "Geometry",
            "--locator",
            "Fixture",
            "--confirmed",
        ],
    )
    assert output.exit_code == 0
    assert json.loads(output.stdout) == result


def test_small_series_and_duplicates():
    result = call("model_audit", **config(upload(b"observed,predicted\n1,2\n1,2\n")))
    assert result["leave_one_out_aafe"] is None
    assert any("duplicate" in text for text in result["warnings"])


@pytest.mark.parametrize(
    "change",
    [
        {"confirmed": False},
        {"observed": "predicted"},
        {"unit": "cm"},
        {"endpoint": " "},
        {"locator": ""},
    ],
)
def test_require_compatible_pairs(change):
    with pytest.raises(ValueError):
        call("model_audit", **(config(upload(PAIRS)) | change))


@pytest.mark.parametrize(
    "table",
    [
        PAIRS + b"0,3\n",
        PAIRS + b"4,\n",
        PAIRS + b"-1,4\n",
        b"observed,predicted,unit\n2,1,cells\n4,4,cm\n",
        b"observed,predicted,study\n2,1,A\n4,4,B\n",
        b"observed,predicted,endpoint\n2,1,A\n4,4,B\n",
    ],
)
def test_do_not_pool_or_impute(table):
    args = config(upload(table))
    with pytest.raises(ValueError):
        call("model_audit", **args)


def test_reject_false_demo_and_unreviewed_table():
    with pytest.raises(ValueError, match="reserved"):
        upload(PAIRS, "Software demo")
    with pytest.raises(ValueError, match="Model evaluation"):
        call("model_audit", **config(upload(PAIRS, "General")))


def test_fixed_demo_has_no_sampling_uncertainty():
    meta = upload(grid_counts())
    params = dict(dataset_id=meta["id"], columns=["observed"], independent=True)
    summary = call("summary", **params)
    assert summary["classification"] == "Non-biological software demonstration"
    assert summary["columns"]["observed"]["sem"] is None
    with pytest.raises(ValueError, match="descriptive"):
        call("confidence", **params)


def test_mapped_cohorts_remain_separate():
    data = b"observed,predicted,stratum\n2,1,A\n4,4,B\n"
    token = call("preview", data=data, filename="fixture.csv")["token"]
    meta = call(
        "import",
        token=token,
        name="Fixture",
        source="Numerical test",
        license="MIT",
        category="Model evaluation",
        units={"observed": "cells", "predicted": "cells"},
        roles={"group": "stratum"},
    )
    with pytest.raises(ValueError, match="one complete stratum"):
        call("model_audit", **config(meta))
