import pytest
from scipy.stats import binomtest

from myobench.schema import Config, Row
from myobench.statistics import calibration, interval, model, paired, pareto, percent, shift


def test_pairs():
    a = paired([1, 2, 3], [2, 2, 2])
    assert a == pytest.approx(dict(mse=2 / 3, mape=4 / 9, mae=2 / 3, rmse=(2 / 3) ** 0.5, r2=0))
    assert paired([1, 2, 3], [3, 2, 1])["spearman"] == -1
    assert paired([1, 2, 3], [3, 2, 1])["pearson"] == pytest.approx(-1)
    with pytest.raises(ValueError):
        paired([1], [1, 2])
    assert percent(0.5, "fraction") == 50
    with pytest.raises(ValueError):
        percent(0.5, "mg")


@pytest.mark.parametrize("k", [0, 1, 5, 10])
@pytest.mark.parametrize("method", ["exact", "wilson"])
def test_interval(k, method):
    assert interval(k, 10, 0.95, method) == pytest.approx(
        [100 * x for x in binomtest(k, 10).proportion_ci(0.95, method=method)], abs=1e-8
    )


def test_calibration():
    m = calibration([1, 4], [4, 4], [0, 1])
    assert m["brier"] == m["ece"] == 0.125
    with pytest.raises(ValueError):
        calibration([5], [1], [0.1])


def test_seed():
    rows = [Row(label=str(i), n=20, events=i, prediction=i / 20) for i in range(10)]
    c = Config(dataset_ids=["fixture"], bootstrap=100)
    a = model(rows, c)
    assert a == model(rows, c)
    assert a["bootstrap"]["mae"] == [0, 0]


def test_effect():
    r = shift(0, 5, 5, 5)
    assert r["risk_difference"] == -1 and r["fisher_p"] == pytest.approx(2 / 252)
    assert r["ci"][1] < 0


def test_frontier():
    result = pareto(
        [
            dict(id=str(i), ece=x, completeness=y)
            for i, (x, y) in enumerate([(0, 0.5), (0.2, 1), (0.3, 0.8), (None, 1)])
        ],
        ["ece", "completeness"],
    )
    assert result["frontier"] == ["0", "1"] and result["excluded"] == ["3"]
