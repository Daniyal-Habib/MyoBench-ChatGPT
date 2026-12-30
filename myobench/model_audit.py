"""Retrospective agreement of paired, pre-existing aggregate values. No fitting or simulation."""

import math
from typing import Any

import numpy as np

from .contracts import ModelAuditRequest
from .datasets import dataset, frame


def audit_model(req: ModelAuditRequest) -> dict[str, Any]:
    """Compare one positive endpoint on one declared scale within one evaluation series."""
    meta = dataset(req.dataset_id)
    if "analytical_sha256" not in meta:
        raise ValueError("Use a reviewed, imported table of fixed aggregate pairs")
    sample = meta["category"] == "Software demo"
    if not sample and (meta["category"] != "Model evaluation" or not req.confirmed):
        raise ValueError("Use Model evaluation and confirm one published endpoint, series and scale")
    observed, predicted = req.observed, req.predicted
    if observed == predicted or not {observed, predicted} <= set(meta["numeric_columns"]):
        raise ValueError("Select distinct numeric observed and published prediction columns")
    if any(meta["units"].get(k) != req.unit for k in (observed, predicted)):
        raise ValueError("Both columns must explicitly use the same declared unit")
    roles = meta.get("roles", {})
    for role in ("year", "denominator", "group", "lower", "upper", "unit"):
        if roles.get(role) in (observed, predicted):
            raise ValueError("A column assigned to " + role + " cannot be an endpoint")
    df = frame(req.dataset_id)
    unit_col = roles.get("unit")
    series_fields = {"study", "study_id", "endpoint", "model", "cohort", "pmid", "doi", "series", "arm"}
    if not sample:
        series_fields.add("group")
        if group := roles.get("group"):
            series_fields.add(group.casefold())
    for col in df.columns:
        if col == unit_col or col.casefold() in {"unit", "units"}:
            labels = df[col].cast(str).str.strip_chars()
            if labels.null_count() or labels.unique().to_list() != [req.unit]:
                raise ValueError("Split mixed or missing units into separate, verified tables")
        if col.casefold() in series_fields:
            if df[col].null_count() or df[col].n_unique() != 1:
                raise ValueError(f"Audit one complete {col} at a time")
    if df.height > 10_000:
        raise ValueError("Use at most 10,000 matched aggregate rows per audit")
    pairs = df.select([observed, predicted])
    for name in (observed, predicted):
        col_values = pairs[name]
        valid = col_values.is_between(1e-100, 1e100).fill_null(False)
        if not valid.all():
            row = int((~valid).arg_true()[0]) + 1
            raise ValueError(
                f"{name}, row {row}: fold errors require complete positive values in [1e-100, 1e100]"
            )
    obs, pred = pairs.to_numpy().T
    n = len(obs)
    ratios = pred / obs
    log_ratios = np.log(ratios)
    magnitudes = np.abs(log_ratios)
    errors = pred - obs
    total = math.fsum(magnitudes)
    sensitivity = None
    if n >= 3:
        # Dropping the largest or smallest contribution gives the two extremes.
        sensitivity = [
            math.exp(math.fsum(np.delete(magnitudes, i)) / (n - 1))
            for i in (np.argmax(magnitudes), np.argmin(magnitudes))
        ]
    warnings = [
        "Descriptive agreement for the supplied rows only. Shared participants, model fitting "
        "or correlated visits may make rows dependent. No sampling CI or prospective inference.",
        "The twofold band is descriptive. It is not a clinical acceptance criterion.",
    ]
    if sample:
        warnings.insert(0, "Software demo using grid counts. No clinical data.")
    else:
        warnings.insert(0, "Source, pairing and endpoint comparability are attested by the importer.")
    if n < 3:
        warnings.append("Fewer than three pairs. Leave-one-out sensitivity withheld.")
    if df.is_duplicated().any():
        warnings.append("Exact duplicate rows retained. Verify that repeated rows are intended.")
    return dict(
        dataset_id=meta["id"],
        source=meta["source"],
        license=meta["license"],
        observed_column=observed,
        predicted_column=predicted,
        confirmed=req.confirmed,
        version=meta["version"],
        sha256=meta["sha256"],
        analytical_sha256=meta["analytical_sha256"],
        locator=req.locator,
        endpoint=req.endpoint,
        classification="Non-biological software demonstration"
        if sample
        else "Retrospective statistical calculation",
        method="Equal-weighted agreement for one series of fixed aggregate pairs",
        units={observed: req.unit, predicted: req.unit},
        n=n,
        mae=float(np.mean(np.abs(errors))),
        rmse=float(np.sqrt(np.mean(errors**2))),
        afe=math.exp(math.fsum(log_ratios) / n),
        aafe=math.exp(total / n),
        within_twofold=int(np.count_nonzero((ratios >= 0.5) & (ratios <= 2))),
        leave_one_out_aafe=sensitivity,
        assumptions=[
            "Rows are already aligned. No values are estimated, imputed or reweighted.",
            "The leave-one-out AAFE range measures sensitivity to a single omitted row.",
        ],
        warnings=warnings,
        pairs=[
            dict(row=i + 1, observed=float(o), predicted=float(p), residual=float(e), ratio=float(r))
            for i, (o, p, e, r) in enumerate(zip(obs, pred, errors, ratios, strict=True))
        ],
    )
