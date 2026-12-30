"""Regression checks for the 0.3 clinical extracts and mapped table imports."""

from hashlib import sha256

import pytest
from statsmodels.stats.weightstats import _tconfint_generic

from myobench.service import call


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))


# Endpoint-specific denominators only. Values checked against the source tables
# linked from benchmarks/sources.md, independently of the JSON catalog.
@pytest.mark.parametrize(
    "key,gene,pmid,expected",
    [
        (
            "capn3-spirometry",
            "CAPN3",
            "27081656",
            [
                ("FVC", "Inclusion", "%", 78.4, 21.4, None),
                ("FEV1", "Inclusion", "%", 86.1, 22.9, None),
            ],
        ),
        (
            "dysf-fvc",
            "DYSF",
            "35179231",
            [
                ("FVC", "Baseline", "%", 90, 18, 162),
                ("FVC", "Year 3", "%", 88, 19, 162),
            ],
        ),
        ("sgcg-fvc", "SGCG", "39336735", [("FVC", "Study assessment", "%", 70, None, 48)]),
        ("capn3-ck", "CAPN3", "40870035", [("Serum CK", "Record review", "U/L", 1907.8, 2076.5, None)]),
        ("dysf-ck", "DYSF", "40870035", [("Serum CK", "Record review", "U/L", 4000, 1414.2, None)]),
        ("ano5-ck", "ANO5", "40870035", [("Serum CK", "Record review", "U/L", 2649, 496.4, None)]),
    ],
)
def test_natural_history_extract(key, gene, pmid, expected):
    report = call("reproduce", report_id=key)
    source = report["source"]
    assert report["kind"] == "clinical"
    assert source["gene"] == gene and source["source_meta"]["pmid"] == pmid
    assert report["sha256"] == report["review"]["sha256"]
    assert [
        (r["label"], r["visit"], r["unit"], r["estimate"], r["sd"], r["n"]) for r in report["rows"]
    ] == expected
    for row in report["rows"]:
        assert row["statistic"] == "mean" and row["locator"] == source["locator"]
        assert row["reported_ci"] is row["calculated_ci"] is row["sem"] is None
        assert row["missing"] == [field for field in ("n", "sd") if row[field] is None]
        assert "events" not in row
    exploratory = call("reproduce", report_id=key, assume_normal=True, level=0.9)
    if key == "dysf-fvc":
        # Both visits use the same participants. No paired change SD is reported.
        assert any("paired change" in text for text in exploratory["warnings"])
        assert len(exploratory["rows"]) == 2
        for row, (_, _, _, mean, sd, n) in zip(exploratory["rows"], expected, strict=True):
            assert row["calculated_ci"] == pytest.approx(
                _tconfint_generic(mean, sd / n**0.5, n - 1, 0.1, "two-sided")
            )
            assert row["calculated_level"] == 0.9 and row["reported_ci"] is None
    else:
        assert all(r["calculated_ci"] is r["sem"] is None for r in exploratory["rows"])


def test_same_source_does_not_enable_group_testing():
    ids = ["capn3-ck", "dysf-ck"]
    comparison = call("compare", report_ids=ids)
    left, right = comparison["reports"]
    assert left["source"]["source"] == right["source"]["source"]
    assert left["rows"][0]["group"] != right["rows"][0]["group"]
    (check,) = comparison["checks"]
    assert check["blocked_by"] and check["tests"] == []
    with pytest.raises(ValueError, match="cannot be ranked"):
        call("pareto", report_ids=ids)


def stage(raw):
    token = call("preview", filename="example.csv", data=raw)["token"]
    return dict(token=token, name="Example", source="Fixture", license="Test")


ROLES = dict(metric="rate", lower="lo", upper="hi", denominator="n", year="yr", unit="scale", group="id")
HEADER = b"original,lo,hi,n,yr,scale,id\n"
ROW = b"8,1,4,25,2020,s,001\n"


def test_all_roles_apply_after_rename_and_preserve_missing_fields():
    # Point estimates need not lie inside the supplied bounds.
    raw = HEADER + ROW + b"0,,0,,9999, s ,002\n"
    data = call(
        "import",
        **stage(raw),
        mapping={"original": "rate"},
        roles=ROLES,
        preset="longitudinal",
        types={"rate": "number"},
        units={"rate": "s", "lo": "s", "hi": "s"},
    )
    assert data["sha256"] == sha256(raw).hexdigest()
    assert data["numeric_columns"] == ["rate", "lo", "hi", "n", "yr"]
    key = data["id"]
    first, second = call("rows", dataset_id=key)["rows"]
    assert first["id"] == "001" and first["rate"] == 8
    assert second == dict(rate=0, lo=None, hi=0, n=None, yr=9999, scale="s", id="002")
    quality = call("quality", dataset_id=key)
    assert quality["preset"] == "longitudinal" and quality["roles"] == ROLES
    assert quality["columns"]["n"]["missing_percent"] == 50
    assert quality["columns"]["lo"]["missing_rows"] == [2]
    assert quality["completeness"] == pytest.approx(12 / 14)


@pytest.mark.parametrize(
    "options,error",
    [
        ({"roles": {"metric": "original"}}, "after renaming"),
        ({"types": {"original": "number"}}, "after renaming"),
        ({"units": {"original": "s"}}, "after renaming"),
        ({"roles": {"metric": "rate", "upper": "rate"}}, "distinct column"),
        ({"roles": {"other": "rate"}}, "Input should be"),
        ({"types": {"rate": "text"}}, "metric requires type number"),
        ({"types": {"scale": "number"}}, "unit requires type text"),
        ({"units": {"rate": "s", "hi": "ms"}}, "units must match"),
        ({"units": {"lo": "ms"}}, "inconsistent units"),
    ],
)
def test_invalid_mapping_allows_correction(options, error):
    params = stage(HEADER + ROW) | dict(mapping={"original": "rate"}, roles=ROLES)
    with pytest.raises(ValueError, match=error):
        call("import", **(params | options))
    assert call("import", **params)["roles"] == ROLES


@pytest.mark.parametrize(
    "bad_row,error",
    [
        (b"bad,0,3,2,2022,s,A", "invalid numbers"),
        (b"2,4,3,2,2022,s,A", "lower bound exceeds upper"),
        (b"2,0,3,2,2022,ms,A", "inconsistent units"),
        (b"2,0,3,2,0,s,A", "year requires"),
        (b"2,0,3,2,2022.5,s,A", "year requires"),
        (b"2,0,3,2,10000,s,A", "year requires"),
        (b"2,0,3,0,2022,s,A", "denominator requires"),
        (b"2,0,3,-1,2022,s,A", "denominator requires"),
        (b"2,0,3,1.1,2022,s,A", "denominator requires"),
        (b"2,0,3,9007199254740992,2022,s,A", "denominator requires"),
    ],
)
def test_role_errors_include_row_beyond_preview(bad_row, error):
    with pytest.raises(ValueError, match=error + r".*rows \[11\]"):
        call("import", **stage(HEADER + ROW * 10 + bad_row), roles=ROLES, mapping={"original": "rate"})


def test_units_missing_on_observations_block_summary():
    data = call("import", **stage(b"value,scale\n1,s\n2,\n"), roles={"unit": "scale", "metric": "value"})
    quality = call("quality", dataset_id=data["id"])
    assert "mean" not in quality["columns"]["value"]
    with pytest.raises(ValueError, match="missing units in scale"):
        call("summary", dataset_id=data["id"], columns=["value"])


def test_preset_does_not_assign_unconfirmed_roles():
    data = call("import", **stage(b"n,year\n0,invalid"), preset="counts")
    assert data["roles"] == {} and data["numeric_columns"] == ["n"]


def test_wilson_excludes_only_incomplete_pairs_and_keeps_row_ids():
    data = call(
        "import",
        **stage(b"hits,n\n1,4\n1,\n0,7\n,9"),
        preset="counts",
        roles={"metric": "hits", "denominator": "n"},
    )
    params = dict(dataset_id=data["id"], method="wilson")
    result = call("confidence", **params, columns=["hits", "n"])
    assert [(r["row"], r["estimate"]) for r in result["intervals"]] == [(1, 0.25), (3, 0)]
    with pytest.raises(ValueError, match="in order"):
        call("confidence", **params, columns=["n", "hits"])
    with pytest.raises(ValueError, match="Missing values"):
        call("confidence", **params, columns=["hits", "n"], missing="raise")
