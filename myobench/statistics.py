"""Float64 statistics for fixed aggregates. No biological model fitting."""

from collections.abc import Sequence
from functools import lru_cache
from typing import Any, overload

import numpy as np
from scipy import stats
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from statsmodels.stats.proportion import confint_proportions_2indep, proportion_confint

from .schema import Config, Method, Row


@overload
def percent(x: float, unit: str) -> float: ...
@overload
def percent(x: None, unit: str) -> None: ...
def percent(x: float | None, unit: str) -> float | None:
    if unit not in {"percent", "fraction"}:
        raise ValueError("Unsupported dimension")
    return None if x is None else x * (100 if unit == "fraction" else 1)


def interval(k: int, n: int, level: float, method: Method) -> list[float]:
    """Return a fresh percentage interval. Cache only immutable numerical pairs."""
    return list(_interval(k, n, level, method))


@lru_cache(maxsize=2048, typed=True)
def _interval(k: int, n: int, level: float, method: Method) -> tuple[float, float]:
    if (
        not isinstance(k, int)
        or not isinstance(n, int)
        or isinstance(k, bool)
        or isinstance(n, bool)
        or method not in ("wilson", "exact")
    ):
        raise ValueError("Invalid count type or method")
    if not 0 <= k <= n or n <= 0 or not 0 < level < 1:
        raise ValueError("Invalid binomial inputs")
    bounds = proportion_confint(
        k, n, alpha=1 - level, method={"exact": "beta", "wilson": "wilson"}[method]
    )
    return float(bounds[0]) * 100, float(bounds[1]) * 100


def paired(y: Sequence[float], p: Sequence[float]) -> dict[str, float]:
    a, b = np.asarray(y, float), np.asarray(p, float)
    if a.ndim != 1 or a.shape != b.shape or not a.size or not np.isfinite([a, b]).all():
        raise ValueError("Finite aligned pairs required")
    out = {
        "mse": float(np.mean((a - b) ** 2)),
        "mae": float(mean_absolute_error(a, b)),
        "rmse": float(root_mean_squared_error(a, b)),
    }
    if (a != 0).all():
        out["mape"] = float(np.mean(np.abs((a - b) / a)))
    if len(a) >= 2 and np.ptp(a) > 0:
        out["r2"] = float(r2_score(a, b))
    if len(a) >= 3 and min(np.ptp(a), np.ptp(b)) > 0:
        out.update(
            pearson=float(stats.pearsonr(a, b).statistic),
            spearman=float(stats.spearmanr(a, b).statistic),
        )
    return {k: v for k, v in out.items() if np.isfinite(v)}


def calibration(
    k: Sequence[int], n: Sequence[int], p: Sequence[float], bins: int = 10, level: float = 0.95
) -> dict:
    a, b, c = map(np.asarray, (k, n, p))
    if not (
        a.shape == b.shape == c.shape
        and a.ndim == 1
        and a.size
        and 1 <= bins <= 100
        and np.isfinite([a, b, c]).all()
        and a.dtype.kind in "iu"
        and b.dtype.kind in "iu"
        and ((b > 0) & (a >= 0) & (a <= b) & (c >= 0) & (c <= 1)).all()
    ):
        raise ValueError("Invalid binomial prediction groups")
    which = np.minimum((c * bins).astype(int), bins - 1)
    points: list[dict[str, Any]] = []
    for i in np.unique(which):
        use = which == i
        total = int(b[use].sum())
        events = int(a[use].sum())
        points.append(
            dict(
                n=total,
                observed=events / total,
                predicted=float(np.average(c[use], weights=b[use])),
                ci=[x / 100 for x in interval(events, total, level, "wilson")],
            )
        )
    return dict(
        brier=float(np.sum(a * (1 - c) ** 2 + (b - a) * c**2) / b.sum()),
        ece=float(sum(q["n"] * abs(q["observed"] - q["predicted"]) for q in points) / b.sum()),
        curve=points,
    )


def model(rows: list[Row], cfg: Config) -> dict[str, Any]:
    """Caller must establish independent, disjoint held-out bins, constant probability per bin."""
    if not rows or any(x.prediction is None or x.events is None or x.n is None for x in rows):
        raise ValueError("Incomplete prediction table")
    k = np.array([x.events for x in rows], int)
    n = np.array([x.n for x in rows], int)
    p = np.array([x.prediction for x in rows], float)

    def compute(idx: np.ndarray) -> dict:
        return paired(k[idx] / n[idx], p[idx]) | calibration(k[idx], n[idx], p[idx], level=cfg.level)

    values = compute(np.arange(len(rows)))
    result = {"curve": values.pop("curve"), "metrics": values, "bootstrap": {}, "warnings": []}
    if len(rows) < 10:
        result["warnings"].append(
            "Fewer than 10 independent groups. Bootstrap withheld. Model diagnostics descriptive only."
        )
        return result
    rng = np.random.default_rng(cfg.seed)
    samples: dict[str, list[float]] = {key: [] for key in values}
    for idx in rng.integers(len(n), size=(cfg.bootstrap, len(n))):
        sample = compute(idx)
        for key in samples:
            if key in sample:
                samples[key].append(sample[key])
    tail = (1 - cfg.level) / 2
    for key, v in samples.items():
        if len(v) == cfg.bootstrap:
            result["bootstrap"][key] = np.quantile(v, [tail, 1 - tail]).tolist()
        else:
            result["warnings"].append(key + " undefined for some resamples. Interval withheld.")
    return result


def shift(k1: int, n1: int, k2: int, n2: int, level: float = 0.95) -> dict:
    """Independent binomial samples only. Two-sided Fisher and Newcombe difference interval."""
    for k, n in [(k1, n1), (k2, n2)]:
        if not 0 <= k <= n or n <= 0:
            raise ValueError("Invalid counts")
    p = float(stats.fisher_exact([[k1, n1 - k1], [k2, n2 - k2]], alternative="two-sided").pvalue)
    bounds = confint_proportions_2indep(
        k1, n1, k2, n2, method="newcomb", compare="diff", alpha=1 - level
    )
    return dict(risk_difference=k1 / n1 - k2 / n2, ci=list(map(float, bounds)), fisher_p=p, level=level)


DIRECTIONS = {
    "rounding_mae_pp": -1,
    "reproducibility": 1,
    "completeness": 1,
    "uncertainty_coverage": 1,
    "ece": -1,
    "brier": -1,
    "latency_ms": -1,
    "throughput": 1,
    "peak_mb": -1,
}
DIRECTIONS.update(
    source_completeness=1, evidence_coverage=1, publications=1, records=1, largest_share=-1
)


def pareto(
    records: list[dict],
    dimensions: list[str],
    directions: dict[str, str] | None = None,
    tolerance: float = 0,
) -> dict:
    """Dominance on quality dimensions. Exact ties remain on the same front."""
    if (
        not dimensions
        or len(set(dimensions)) != len(dimensions)
        or not set(dimensions) <= DIRECTIONS.keys()
    ):
        raise ValueError("Select unique supported dimensions")
    if (
        not np.isfinite(tolerance)
        or tolerance < 0
        or any(x not in ("min", "max") for x in (directions or {}).values())
    ):
        raise ValueError("Invalid tolerance or direction")
    sign = DIRECTIONS | {d: (1 if v == "max" else -1) for d, v in (directions or {}).items()}
    eligible = {}
    missing = []
    for r in records:
        if any(r.get(d) is None or not np.isfinite(r[d]) for d in dimensions):
            missing.append(r["id"])
        else:
            eligible[r["id"]] = np.array([sign[d] * r[d] for d in dimensions])
    dominated = {
        i: [j for j, w in eligible.items() if np.all(w >= v) and np.any(w > v + tolerance)]
        for i, v in eligible.items()
    }
    return {
        "dimensions": dimensions,
        "directions": {d: "max" if sign[d] == 1 else "min" for d in dimensions},
        "frontier": [i for i, a in dominated.items() if not a],
        "excluded": missing,
        "dominated_by": dominated,
        "tolerance": tolerance,
    }


def classification(rows: list[Row]) -> dict[str, float | None]:
    """Class counts from published binary decisions, without applying a new threshold."""
    if not rows or any(r.n is None or r.events is None or r.predicted_class is None for r in rows):
        raise ValueError("Reported decisions and complete aggregate counts required")
    tp = fp = tn = fn = 0
    for r in rows:
        assert r.events is not None and r.n is not None
        if r.predicted_class:
            tp += r.events
            fp += r.n - r.events
        else:
            fn += r.events
            tn += r.n - r.events

    def safe(a: int, b: int) -> float | None:
        return a / b if b else None

    recall, specificity = safe(tp, tp + fn), safe(tn, tn + fp)
    return dict(
        accuracy=safe(tp + tn, tp + tn + fp + fn),
        precision=safe(tp, tp + fp),
        recall=recall,
        specificity=specificity,
        f1=safe(2 * tp, 2 * tp + fp + fn),
        balanced_accuracy=(recall + specificity) / 2
        if recall is not None and specificity is not None
        else None,
    )
