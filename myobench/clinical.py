"""Audit published clinical summaries with no individual-level reconstruction."""

import math
from typing import Any

from scipy.stats import t

from .catalog import digest, review
from .schema import ClinicalReport


def clinical_result(report: ClinicalReport, level: float, assume_normal: bool = False) -> dict:
    """Keep source intervals, dispersion and optional mean estimates in distinct fields."""
    if not 0.8 <= level <= 0.999:
        raise ValueError("Unsupported confidence level")
    source = report.model_dump()
    record = review(report)
    if digest(source) != record["sha256"]:
        raise ValueError("Source hash mismatch")
    rows: list[dict[str, Any]] = []
    counts = report.rows[0].statistic == "count"
    if counts and assume_normal:
        raise ValueError("A clinical case series does not support a normal mean interval")
    warnings = list(report.assumptions)
    for r in report.rows:
        missing = [k for k in ("n", "sd" if r.statistic == "mean" else "level") if getattr(r, k) is None]
        reported = [r.lower, r.upper] if r.lower is not None and r.upper is not None else None
        reasons = []
        calc = None
        sem = None
        if reported:
            if not reported[0] <= r.estimate <= reported[1]:
                reasons.append(
                    "Point estimate outside the printed limits. Recheck the original interval."
                )
        if counts:
            missing = []
            reasons.append("Selected cases from one series. No population interval estimated.")
        elif r.statistic == "LSMD":
            reasons.append("Adjusted contrast. The fitted model and its covariance are unavailable.")
        elif r.n is None or r.sd is None:
            reasons.append("Missing endpoint n or SD. A mean interval cannot be estimated.")
        elif r.n < 3 or not r.sd:
            reasons.append(
                "Fewer than three observations or zero printed spread. Mean interval withheld."
            )
        elif assume_normal:
            sem = r.sd / math.sqrt(r.n)
            margin = float(t.ppf((1 + level) / 2, r.n - 1)) * sem
            calc = [r.estimate - margin, r.estimate + margin]
            if not all(math.isfinite(v) for v in calc):
                raise ValueError("Non-finite interval")
        else:
            reasons.append("Mean interval requires independent participants and approximate normality.")
        if r.n is not None and r.n < 30:
            reasons.append("Small cohort. Distributional assumptions cannot be checked from summaries.")
        if r.n is None:
            reasons.append("Endpoint denominator unavailable. Study enrollment cannot replace it.")
        rows.append(
            dict(
                **r.model_dump(),
                reported_ci=reported,
                reported_width=reported[1] - reported[0] if reported else None,
                contains_estimate=reported[0] <= r.estimate <= reported[1] if reported else None,
                sem=sem,
                calculated_ci=calc,
                calculated_level=level if calc else None,
                missing=missing,
                warnings=reasons,
                status="Published aggregate",
            )
        )
    if assume_normal and any(x["calculated_ci"] for x in rows):
        warnings.append(
            "Analyst-assumed independent, approximately normal participant values within each visit. Unadjusted t limits use rounded summaries and can cross physical bounds."
        )
    warnings.append(
        "Published phenotype counts only. Selected categories share the same total. No pooling or inference."
        if counts
        else "Continuous endpoints only. Source means and adjusted differences cannot be reproduced from the available summaries. No event rates, pooling or efficacy inference."
    )
    missing_n = sum(r.n is None for r in report.rows)
    formula = "Published summaries retained at the reported visit and in the source unit."
    if counts:
        formula = "Reported case counts and series total retained. No estimates calculated."
    if any(x["reported_ci"] for x in rows):
        formula += " Reported CI width = upper − lower. Check whether the published interval contains its estimate."
    if any(x["calculated_ci"] for x in rows):
        formula += " Mean CI = mean ± t(1 − alpha/2, n − 1) × SD / √n for n ≥ 3 and positive SD. No adjustment or clipping."
    return dict(
        id=report.id,
        kind="clinical",
        source=source,
        sha256=digest(source),
        review=record,
        method="Published summaries",
        level=level if assume_normal else None,
        assume_normal=assume_normal,
        formula=formula,
        classification=dict(
            estimate="Published summary",
            sd="Reported standard deviation",
            reported_ci="Reported interval",
            calculated_ci="Statistical estimate",
            missing="Unavailable inputs",
        ),
        rows=rows,
        warnings=warnings,
        summary=dict(
            rows=len(rows),
            reported_intervals=sum(x["reported_ci"] is not None for x in rows),
            reported_sd=sum(r.sd is not None for r in report.rows),
            calculated_intervals=sum(x["calculated_ci"] is not None for x in rows),
            missing_n=missing_n,
            interval_discrepancies=sum(x["contains_estimate"] is False for x in rows),
        ),
    )
