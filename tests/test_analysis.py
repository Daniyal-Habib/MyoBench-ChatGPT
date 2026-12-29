import pytest
import numpy as np
from scipy import stats
from myobench.analysis import call, convert, describe
from myobench import datasets


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))


def load(data):
    stage = datasets.preview("fixture.csv", data.encode())
    return datasets.call(
        "import", token=stage["token"], name="Software fixture", source="Test", license="MIT"
    )["id"]


@pytest.fixture
def sample():
    return dict(
        dataset_id=load("x,y,g\n1,3,a\n2,7,a\n3,4,a\n4,9,b\n5,1,b\n6,15,b"),
        columns=["x", "y"],
        independent=True,
    )


def test_audit():
    a = call("audit", dataset_id="length-sgcb")
    assert a["difference"] == 0
    assert sum(x["percent"] for x in a["components"]) == pytest.approx(100)
    assert convert(1, "mg", "ug") == pytest.approx(1000)
    assert convert(1, "knt", "nt") == 1000
    with pytest.raises(ValueError):
        convert(10, "nt", "bp")


def test_missing():
    uid = load("label,value,unit,reported_total,total_unit\na,1,cm,2,cm\nb,,cm,2,cm")
    a = call("audit", dataset_id=uid)
    assert a["difference"] is None and a["warnings"]
    with pytest.raises(ValueError):
        call("summary", dataset_id=uid, columns=["value"], missing="raise")


def test_summary(sample):
    out = call("summary", **sample)["columns"]["x"]
    assert out["median"] == 3.5 and out["std"] == pytest.approx(np.sqrt(3.5))
    assert sum(i["count"] for i in out["histogram"]) == 6
    assert out["ecdf"][-1]["y"] == 1
    assert describe(np.array([1]))["std"] is None
    assert describe(np.array([]))["mean"] is None


@pytest.mark.parametrize("method", ["t", "normal", "bootstrap"])
def test_ci(sample, method):
    result = call("confidence", **sample, method=method)
    assert result == call("confidence", **sample, method=method)
    ci = result["intervals"][0]
    assert ci["lower"] < 3.5 < ci["upper"]
    if method == "t":
        assert ci["lower"] == pytest.approx(
            stats.t.interval(0.95, 5, loc=3.5, scale=np.sqrt(3.5 / 6))[0]
        )


def test_wilson():
    result = call("confidence", dataset_id="sgcb-r4", columns=["events", "n"], method="wilson")
    assert result["intervals"][0]["estimate"] == pytest.approx(5 / 6)
    with pytest.raises(ValueError):
        call("confidence", dataset_id="sgcb-r4", columns=["events"], independent=True)


@pytest.mark.parametrize("method", ["pearson", "spearman", "kendall"])
def test_corr(sample, method):
    pair = call("correlation", **sample, method=method)["pairs"][0]
    assert pair["p"] == pytest.approx(pair["adjusted_p"])
    assert pair["n"] == 6


@pytest.mark.parametrize(
    "method",
    [
        "student",
        "welch",
        "paired",
        "wilcoxon",
        "mannwhitney",
        "anova",
        "kruskal",
        "ks",
        "levene",
        "chi2",
        "fisher",
        "shapiro",
    ],
)
def test_tests(sample, method):
    if method in ["fisher", "chi2"]:
        sample["dataset_id"] = load("x,y\n10,25\n12,7")
    if method == "shapiro":
        sample["columns"] = ["x"]
    out = call("test", **sample, method=method)
    assert 0 <= out["p"] <= 1
    if method == "welch":
        assert out["p"] == pytest.approx(
            stats.ttest_ind([1, 2, 3, 4, 5, 6], [3, 7, 4, 9, 1, 15], equal_var=False).pvalue
        )


def test_group(sample):
    a = call("test", **(sample | dict(columns=["x"], group="g")))
    assert a["sizes"] == [3, 3]
    with pytest.raises(ValueError):
        call("test", **(sample | dict(independent=False)))


def test_uncertain_independence(sample):
    output = call("summary", dataset_id=sample["dataset_id"], columns=["x"])
    assert output["columns"]["x"]["sem"] is None
    assert call("summary", **sample)["columns"]["x"]["sem"] > 0
    with pytest.raises(ValueError):
        call("confidence", dataset_id="protein-properties", columns=["mass_da"], independent=True)
