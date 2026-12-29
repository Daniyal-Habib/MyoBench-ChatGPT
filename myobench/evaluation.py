"""One calculation per endpoint. No pooling over overlapping observations."""

from statistics import mean

import numpy as np

from typing import Any
from .schema import Config, Report, Method
from .statistics import classification, interval, model, percent, shift


def evaluate(report: Report, cfg: Config) -> dict:
    """Reproduce proportions and eligible held-out metrics without pooling endpoints."""
    rows = []
    alternate: Method = "exact" if cfg.method == "wilson" else "wilson"
    for r in report.rows:
        k, n = r.events, r.n
        observed = percent(r.reported, report.unit)
        tol = percent(0.5 * 10**-r.digits, report.unit)
        row: dict[str, Any] = dict(
            label=r.label,
            n=n,
            events=k,
            reported=observed,
            reported_ci=[percent(r.lower, report.unit), percent(r.upper, report.unit)]
            if r.lower is not None and r.upper is not None
            else None,
            reported_method=r.interval,
            reported_level=r.level,
            prediction=r.prediction,
            reproduced=None,
            ci=None,
            sensitivity=None,
            delta=None,
            match=None,
            interval_match=None,
            missing=[name for name in ("n", "events", "reported") if getattr(r, name) is None],
        )
        if k is not None and n is not None:
            rate = 100 * k / n
            row.update(
                reproduced=rate,
                ci=interval(k, n, cfg.level, cfg.method),
                sensitivity=interval(k, n, cfg.level, alternate),
            )
            if observed is not None:
                row.update(delta=rate - observed, match=bool(abs(rate - observed) <= tol + 1e-10))
            if (
                r.interval == cfg.method
                and r.level == cfg.level
                and r.lower is not None
                and r.upper is not None
            ):
                row["interval_match"] = all(
                    abs(x - percent(y, report.unit)) <= tol + 1e-10
                    for x, y in zip(row["ci"], [r.lower, r.upper])
                )
        rows.append(row)
    valid = [x for x in rows if x["ci"] is not None]
    matched = [x for x in valid if x["match"] is not None]
    counts = [r.n for r in report.rows if r.n]
    fields = len(rows) * 3
    missing = sum(len(r["missing"]) for r in rows)
    summary: dict[str, Any] = dict(
        rows=len(rows),
        complete_counts=len(valid),
        verified=len(matched),
        matches=sum(x["match"] for x in matched),
        missing=missing,
        fields=fields,
        completeness=(fields - missing) / fields,
        uncertainty_coverage=len(valid) / len(rows),
        reproducibility=mean(int(x["match"]) for x in matched) if matched else None,
        rounding_mae_pp=mean(abs(x["delta"]) for x in matched) if matched else None,
        source_intervals_checked=sum(x["interval_match"] is not None for x in rows),
        n_range=[min(counts), max(counts)] if counts else None,
        n_median=float(np.median(counts)) if counts else None,
    )
    warnings = []
    predictions = {}
    if any(x.prediction is not None for x in report.rows):
        if not report.independent or report.holdout is not True:
            warnings.append(
                "Overlap or leakage risk. Independent held-out prediction groups unconfirmed. Metrics withheld."
            )
        elif any(x.prediction is None or x.events is None or x.n is None for x in report.rows):
            warnings.append("Incomplete prediction coverage. Model metrics withheld.")
        else:
            predictions = model(report.rows, cfg)
            warnings.extend(predictions["warnings"])
            summary.update(predictions["metrics"])
    if any(x.predicted_class is not None for x in report.rows):
        if (
            report.independent
            and report.holdout
            and all(x.predicted_class is not None and x.n and x.events is not None for x in report.rows)
        ):
            summary.update(classification(report.rows))
            warnings.append(
                "Classification metrics describe the published held-out groups only. Sampling uncertainty is not estimated for classification metrics."
            )
        else:
            warnings.append(
                "Classification withheld. Complete disjoint held-out groups and original decisions required."
            )
    comparisons = {}
    for key, value in report.reported_metrics.items():
        calculated = (
            summary.get(key)
            if key
            in {
                "mae",
                "mse",
                "rmse",
                "mape",
                "r2",
                "pearson",
                "spearman",
                "brier",
                "ece",
                "accuracy",
                "precision",
                "recall",
                "specificity",
                "f1",
                "balanced_accuracy",
            }
            else None
        )
        gap = None if calculated is None else abs(calculated - value)
        status = (
            "Insufficient data"
            if gap is None
            else "Verified"
            if gap <= report.metric_tolerance
            else "Reproduction mismatch"
        )
        comparisons[key] = dict(
            reported=value,
            reproduced=calculated,
            absolute_discrepancy=gap,
            relative_discrepancy=gap / abs(value) if value and gap is not None else None,
            tolerance=report.metric_tolerance,
            status=status,
        )
        if status != "Verified":
            warnings.append(key + " • " + status + ". Review inputs and published methodology.")
    return dict(
        metric_checks=comparisons,
        id=report.id,
        rows=rows,
        summary=summary,
        model=predictions,
        warnings=warnings,
        sensitivity_method=alternate,
        level=cfg.level,
        method=cfg.method,
        unit="percent",
    )


def compare(a: Report, b: Report, level: float = 0.95) -> dict:
    """Compare independent groups only when study metadata supports a common estimand."""
    diff = [
        f for f in ("gene", "modality", "method", "time", "cohort") if getattr(a, f) != getattr(b, f)
    ]
    for field in ("species", "design", "normalization", "population_id"):
        if field == "population_id":
            if (
                not a.source_meta.get(field)
                or not b.source_meta.get(field)
                or a.source_meta[field] == b.source_meta[field]
            ):
                diff.append("population independence unknown")
        elif not a.source_meta.get(field) or a.source_meta.get(field) != b.source_meta.get(field):
            diff.append(field + " differs or unknown")
    if any(
        a.source_meta.get(k) and a.source_meta[k].casefold() == b.source_meta.get(k, "").casefold()
        for k in ("doi", "pmid", "trial_id")
    ):
        diff.append("shared publication or trial identifier")
    if a.source == b.source or not a.independent or not b.independent:
        diff.append("independent populations unconfirmed")

    def eligible(r: Report) -> dict:
        return {x.label: x for x in r.rows if x.n and x.events is not None}

    x, y = eligible(a), eligible(b)
    common = sorted(x.keys() & y.keys())
    if not common:
        diff.append("no common complete endpoint")
    tests = []
    if not diff:
        for key in common:
            data = shift(x[key].events, x[key].n, y[key].events, y[key].n, level)
            adjusted = min(data["fisher_p"] * len(common), 1.0)
            tests.append(dict(label=key, **data, adjusted_p=adjusted, flag=adjusted < 1 - level))
    return dict(
        left=a.id,
        right=b.id,
        blocked_by=diff,
        tests=tests,
        interpretation="Distribution shift unassessed"
        if diff
        else "Exploratory only. Bonferroni within pair. Independence asserted by curator, unverified.",
    )
