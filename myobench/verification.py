"""Independent arithmetic checks for retrospective reporting."""

from decimal import Decimal

import numpy as np
from scipy.stats import binomtest

from .catalog import builtins, digest, genes
from .schema import Config, Report


def reference(r: Report, source: dict) -> dict:
    gene = genes.get(r.gene)
    return dict(
        gene=gene.model_dump() if gene else None,
        unit=r.unit,
        validated=bool(gene and source.get("sha256") == digest(r.model_dump())),
        assumptions=r.assumptions,
        missing_fields={
            x.label: [k for k in ("events", "n", "reported") if getattr(x, k) is None] for x in r.rows
        },
    )


def critic(r: Report, cfg: Config) -> dict:
    values = []
    for x in r.rows:
        if x.n and x.events is not None:
            ci = binomtest(x.events, x.n).proportion_ci(cfg.level, method=cfg.method)
            values.append(
                dict(label=x.label, rate=float(Decimal(100) * x.events / x.n), ci=[v * 100 for v in ci])
            )
    original = builtins.get(r.id)
    return dict(
        source=r.source,
        locator=r.locator,
        aligned=original is None or original == r,
        values=values,
        rationale="Decimal ratios and SciPy intervals checked against frozen extraction. Original article not re-fetched."
        if original
        else "Local reviewer attestation only. Arithmetic checked independently. Source transcription unverified.",
    )


def safety(r: Report, ref: dict, calc: dict, check: dict) -> dict:
    warnings = list(calc["warnings"])
    veto = []
    if not ref["validated"] or not check["aligned"]:
        veto.append("Reference or source hash mismatch")
    if not r.safety:
        warnings.append("No safety observations in this extract.")
    if not r.independent:
        warnings.append("Possible overlap. No pooling or independent-group testing.")
    if any(x.n and x.n < 30 for x in r.rows):
        warnings.append("Small sample (n < 30). Intervals may be wide and discrete.")
    if calc["summary"]["missing"]:
        warnings.append("Missing fields retained. No imputation.")
    if not calc["summary"]["source_intervals_checked"]:
        warnings.append("No matching published interval to verify. Calculated intervals are estimates.")
    for metric, comparison in calc.get("metric_checks", {}).items():
        if comparison["status"] == "Reproduction mismatch":
            veto.append(metric + " differs from the reported value beyond tolerance.")
    if not calc["model"]:
        warnings.append("No eligible held-out model data. Calibration and leakage cannot be assessed.")
    warnings.append(
        "Selected population and endpoints. Selection bias possible. No extrapolation or therapeutic conclusions."
    )
    if len(calc["rows"]) != len(r.rows):
        veto.append("Dropped rows")
    expected = {x["label"]: x for x in check["values"]}
    for row in calc["rows"]:
        label = row["label"]
        if label in expected:
            v = expected[label]
            if (
                row["ci"] is None
                or row["reproduced"] is None
                or not np.allclose(
                    [row["reproduced"], *row["ci"]], [v["rate"], *v["ci"]], rtol=0, atol=1e-6
                )
            ):
                veto.append(label + " independent verification failed")
        elif row["ci"] is not None or row["reproduced"] is not None:
            veto.append(label + " unsupported result")
        if row["match"] is False or row["interval_match"] is False:
            veto.append(label + " disagrees with publication at stated precision")
    return dict(
        veto=veto,
        warnings=warnings,
        decision="withheld" if veto else "released",
        rationale=check["rationale"],
    )
