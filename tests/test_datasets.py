import io
import pytest
import polars as pl
from openpyxl import Workbook
from myobench.datasets import call, preview, frame, dataset


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))


def commit(stage, **params):
    return call(
        "import", token=stage["token"], name="Fixture", source="Software tests", license="MIT", **params
    )


@pytest.mark.parametrize("ext", ["csv", "tsv", "json", "jsonl", "xlsx", "parquet"])
def test_import(ext):
    df = pl.DataFrame({"x": [1, 2, 2], "y": ["a", None, None]})
    f = io.BytesIO()
    if ext == "xlsx":
        b = Workbook()
        b.active.append(df.columns)
        for r in df.rows():
            b.active.append(r)
        b.save(f)
    elif ext == "parquet":
        df.write_parquet(f)
    elif ext == "json":
        df.write_json(f)
    elif ext == "jsonl":
        df.write_ndjson(f)
    else:
        df.write_csv(f, separator="," if ext == "csv" else "\t")
    stage = preview("demo." + ext, f.getvalue())
    assert stage["quality"]["duplicates"] == 1 and stage["quality"]["missing"] == 2
    v = commit(stage, mapping={"x": "X"}, units={"X": "mg"})
    assert frame(v["id"]).rows() == df.rows()
    assert call("rows", dataset_id=v["id"], sort="X", desc=True, limit=1)["rows"][0]["X"] == 2
    assert call("rows", dataset_id=v["id"], search="A")["total"] == 1
    v2 = commit(preview("another.csv", b"x\n1"), parent_id=v["id"], version="2")
    assert call("versions", dataset_id=v2["id"]) == [v2, v]
    assert dataset(v["id"]) == v


@pytest.mark.parametrize(
    "name,raw",
    [
        ("a.csv", b"x,x\n1,2"),
        ("../a.csv", b"x\n1"),
        ("a.csv", b"x\ninf"),
        ("a.csv", b"x\n1,2"),
        ("bad.xls", b"x\n1"),
        ("a.json", b'[{"x":1,"x":2}]'),
    ],
)
def test_invalid(name, raw):
    with pytest.raises(ValueError):
        preview(name, raw)


def test_invalid_types():
    stage = preview("a.csv", b"x\n3\nbad")
    assert stage["quality"]["warnings"]
    with pytest.raises(ValueError):
        commit(stage, types={"x": "number"})


def test_builtins():
    assert "mass_da" in dataset("protein-properties")["numeric_columns"]
    assert frame("length-sgcb").height > 0
    assert call("quality", dataset_id="sgcb-r4")["row_count"] == 12


def test_mappings_and_pages():
    stage = preview("pages.csv", b"x,name\n1,alpha\n3,beta\n5,omicron")
    for p in [
        dict(mapping={"x": "name"}),
        dict(mapping={"xx": "value"}),
        dict(types={"xx": "number"}),
        dict(units={"z": "nt"}),
    ]:
        with pytest.raises(ValueError):
            commit(stage, **p)
    v = commit(stage, mapping={"x": "Value; SELECT something"})
    query = dict(dataset_id=v["id"], limit=1, offset=1, search="A")
    result = call("rows", **query, sort="Value; SELECT something")
    assert result["total"] == 2 and result["rows"][0]["name"] == "beta"
    with pytest.raises(ValueError):
        call("rows", **query, sort="Value")
    with pytest.raises(ValueError):
        call("rows", dataset_id=v["id"], limit=1001)
