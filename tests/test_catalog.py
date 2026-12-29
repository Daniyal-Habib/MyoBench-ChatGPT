import json

import pytest

from myobench.catalog import builtins, catalog, genes, read, register
from myobench.schema import Report


def test_registry():
    assert len(genes) == 13 and len(builtins) == 7
    assert {r.modality for r in builtins.values()} == {"AOC", "AAV", "LNP"}
    assert builtins["sgcb-r4"].rows[0].events == 5


@pytest.mark.parametrize(
    "edit",
    [
        {"events": 7},
        {"events": True},
        {"events": -2},
        {"n": 0},
        {"reported": 101},
        {"prediction": 1.01},
        {"events": "1"},
        {"reported": float("nan")},
    ],
)
def test_invalid(edit):
    d = builtins["sgcb-r4"].model_dump()
    d["rows"][0].update(edit)
    with pytest.raises(ValueError):
        Report.model_validate(d)


@pytest.mark.parametrize("ext", ["json", "csv", "parquet", "duckdb", "sqlite"])
def test_roundtrip(tmp_path, ext, monkeypatch):
    import sqlite3

    import duckdb
    import polars as pl

    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))
    p = tmp_path / ("test." + ext)
    r = builtins["sgcb-r4"].model_copy(update={"id": "testing", "version": "test"})
    d = r.model_dump()
    rows = d.pop("rows")
    d["reported_metrics"] = json.dumps(d["reported_metrics"])
    d["source_meta"] = json.dumps(d["source_meta"])
    d["assumptions"] = json.dumps(d["assumptions"])
    data = [
        {
            k: str(v).lower() if isinstance(v, bool) else str(v)
            for k, v in (d | row).items()
            if v is not None
        }
        for row in rows
    ]
    if ext == "json":
        p.write_text(r.model_dump_json())
    elif ext == "csv":
        pl.DataFrame(data).write_csv(p)
    elif ext == "parquet":
        pl.DataFrame(data).write_parquet(p)
    else:
        db = (sqlite3 if ext == "sqlite" else duckdb).connect(str(p))
        db.execute("CREATE TABLE aggregates (" + ",".join('"' + x + '" varchar' for x in data[0]) + ")")
        db.executemany(
            "INSERT INTO aggregates VALUES (" + ",".join("?" for _ in data[0]) + ")",
            [list(x.values()) for x in data],
        )
        db.commit()
        db.close()
    assert read(p) == r
    with pytest.raises(ValueError):
        register(p, r.source, r.license, "test", False)
    register(p, r.source, r.license, "test", True)
    assert catalog()["testing"] == r
    with pytest.raises(ValueError):
        register(p, r.source, r.license, "test", True)
