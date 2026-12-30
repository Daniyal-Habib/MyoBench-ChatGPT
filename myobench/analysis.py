"""Retrospective statistics and verification of reported component totals.

All calculations use float64. Omission operates on aligned rows for paired methods.
No inference across the non-independent endpoint rows of curated studies.
"""

from __future__ import annotations
from functools import lru_cache
from itertools import combinations
from typing import Any
import json
import math
import numpy as np
import polars as pl
from scipy import stats as st
from statsmodels.stats.multitest import multipletests
from .contracts import AuditRequest, StatsRequest
from .datasets import dataset, frame
from .statistics import interval
from . import catalog

Record = dict[str, Any]


@lru_cache
def _units() -> dict[str, Any]:
    import pint

    u = pint.UnitRegistry()
    result = {}
    for names in [
        "nm um mm cm m pm",
        "ng ug mg g kg pg",
        "Da kDa MDa",
        "nL uL mL L",
        "s ms min h",
        "mol mmol umol nmol",
        "percent dimensionless",
    ]:
        for name in names.split():
            result[name] = u.Unit(name)
    for name in ("nt", "bp", "aa"):
        u.define(f"myo_{name} = [myo_{name}]")
        result[name] = u.Unit("myo_" + name)
        result["k" + name] = 1000 * result[name]
    result.update({"%": result["percent"], "fraction": result["dimensionless"], "kb": result["kbp"]})
    return result


def convert(value: float, source: str, target: str) -> float:
    """Convert allow-listed units. Nucleotides, base pairs and residues are distinct."""
    units = _units()
    try:
        a, b = (units[str(x).replace("μ", "u").replace("µ", "u")] for x in (source, target))
        scale = (1 * a) / (1 * b)
        if not scale.dimensionless:
            raise ValueError("Incompatible dimensions")
        out = float(value) * float(scale.to_base_units().magnitude)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Unsupported conversion from {source} to {target}") from exc
    if not math.isfinite(out):
        raise ValueError("Invalid converted value")
    return out


def audit(req: AuditRequest) -> Record:
    """Recalculate a single published dimensional total without imputing absent components."""
    if req.dataset_id in catalog.measurements:
        catalog.annotation_check(req.dataset_id)
    meta = dataset(req.dataset_id)
    df = frame(req.dataset_id)
    required = ["label", "value", "unit", "reported_total", "total_unit"]
    if not set(required) <= set(df.columns) or len(df) > 1000:
        raise ValueError("Expected at most 1,000 rows with " + ", ".join(required))
    if df["label"].n_unique() != len(df) or df["label"].null_count():
        raise ValueError("Every component needs a unique label")
    units = df["total_unit"].drop_nulls().unique().to_list()
    totals = df["reported_total"].drop_nulls().unique().to_list()
    if len(units) > 1 or len(totals) > 1:
        raise ValueError("Conflicting reported totals or units")
    target = req.unit or (str(units[0]) if units else None)
    if not target:
        raise ValueError("Missing total unit")
    reported = convert(float(totals[0]), units[0], target) if totals and units else None
    if reported is not None and reported < 0:
        raise ValueError("Negative total")
    warnings = []
    components = []
    values = []
    for row in df.to_dicts():
        value = row["value"]
        converted = None
        if value is None or not row["unit"]:
            warnings.append(f"{row['label']}: missing measurement or unit. Sum withheld.")
        else:
            converted = convert(float(value), row["unit"], target)
            if converted < 0:
                raise ValueError("Negative component size")
            values.append(converted)
        components.append(row | dict(converted=converted))
    result = math.fsum(values) if len(values) == len(df) else None
    if reported is None:
        warnings.append("Missing reported total or unit. Cannot verify agreement.")
    if reported == 0:
        warnings.append("Relative discrepancy undefined for zero reference.")
    delta = result - reported if result is not None and reported is not None else None
    relative = delta / reported if delta is not None and reported else None
    if (
        result is not None
        and reported is not None
        and not math.isclose(result, reported, rel_tol=1e-12, abs_tol=0)
    ):
        warnings.append(
            "Recalculated total differs at relative tolerance 1e-12. Review source precision."
        )
    for c in components:
        c["percent"] = 100 * c["converted"] / result if result else None
    return dict(
        input_classification=meta["classification"],
        dataset_id=req.dataset_id,
        components=components,
        unit=target,
        reported=reported,
        recalculated=result,
        difference=delta,
        absolute_difference=abs(delta) if delta is not None else None,
        relative_difference=relative,
        percentage_difference=100 * relative if relative is not None else None,
        ratio=result / reported if reported and result is not None else None,
        method="Sum of converted components. Difference = sum − reported. Relative difference = difference / reported.",
        warnings=warnings,
        source=meta["source"],
        version=meta["version"],
        sha256=meta["sha256"],
        classification="Derived mathematical measurements",
    )


def _points(x: np.ndarray, y: np.ndarray) -> list[Record]:
    return [dict(x=float(a), y=float(b)) for a, b in zip(x, y)]


def describe(x: np.ndarray, missing: int = 0) -> Record:
    """Return unbiased sample dispersion and shape statistics plus bounded distribution traces."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 1 or not np.isfinite(x).all():
        raise ValueError("Expected finite one-dimensional data")
    n = len(x)
    if not n:
        return dict(
            count=0,
            missing=missing,
            mean=None,
            median=None,
            std=None,
            min=None,
            max=None,
            q1=None,
            q3=None,
            histogram=[],
            ecdf=[],
            kde=[],
            qq=[],
        )
    ordered = np.sort(x)
    unique, freq = np.unique(x, return_counts=True)
    idx = np.unique(np.linspace(0, n - 1, min(256, n), dtype=int))
    grid = ordered[idx]
    probs = (idx + 0.5) / n
    hist, edges = np.histogram(x, bins=min(40, int(np.ceil(np.sqrt(n)))) if len(unique) > 1 else 1)
    q1, med, q3 = np.quantile(x, [0.25, 0.5, 0.75])
    mu = float(np.mean(x))
    sd = float(np.std(x, ddof=1)) if n > 1 else None
    varying = bool(sd)
    modes = unique[freq == freq.max()] if freq.max() > 1 else np.array([])
    kde = []
    if varying and n >= 3:
        g = np.linspace(ordered[0], ordered[-1], 64)
        try:
            kde = _points(g, st.gaussian_kde(x)(g))
        except np.linalg.LinAlgError:
            pass
    return dict(
        count=n,
        missing=missing,
        missing_percent=100 * missing / (n + missing),
        sum=float(np.sum(x)),
        mean=mu,
        median=float(med),
        mode=modes[:100].tolist(),
        mode_count=len(modes),
        min=float(ordered[0]),
        max=float(ordered[-1]),
        range=float(np.ptp(x)),
        variance=sd**2 if sd is not None else None,
        std=sd,
        sem=sd / math.sqrt(n) if sd is not None else None,
        q1=float(q1),
        q3=float(q3),
        iqr=float(q3 - q1),
        mad=float(np.median(abs(x - med))),
        cv=sd / mu if mu > 0 and sd is not None and ordered[0] >= 0 else None,
        skewness=float(st.skew(x, bias=False)) if varying and n >= 3 else None,
        kurtosis=float(st.kurtosis(x, bias=False)) if varying and n >= 4 else None,
        percentiles={str(q): float(np.percentile(x, q)) for q in (1, 5, 10, 25, 50, 75, 90, 95, 99)},
        histogram=[
            dict(lower=float(a), upper=float(b), count=int(k)) for a, b, k in zip(edges, edges[1:], hist)
        ],
        ecdf=_points(grid, np.searchsorted(ordered, grid, side="right") / n),
        qq=_points(st.norm.ppf(probs), grid),
        kde=kde,
    )


def _confidence(x: np.ndarray, q: StatsRequest, method: str) -> Record:
    n = len(x)
    if method == "wilson":
        if not n or not np.isin(x, [0, 1]).all():
            raise ValueError("Wilson requires binary outcomes or events and denominators")
        a, b = np.array(interval(int(x.sum()), n, q.level, "wilson")) / 100
    else:
        if n < 2 or np.ptp(x) == 0:
            raise ValueError("Mean interval requires at least two nonconstant observations")
        if method == "bootstrap":
            if n < 5 or n > 20000:
                raise ValueError("Bootstrap supports 5–20,000 independent observations")
            rng = np.random.default_rng(q.seed)
            means = np.concatenate([rng.choice(x, size=(50, n)).mean(axis=1) for _ in range(40)])
            a, b = np.quantile(means, [(1 - q.level) / 2, (1 + q.level) / 2])
        elif method in {"t", "normal"}:
            critical = (
                st.t.ppf((1 + q.level) / 2, n - 1) if method == "t" else st.norm.ppf((1 + q.level) / 2)
            )
            a, b = x.mean() + np.array([-1, 1]) * critical * st.sem(x)
        else:
            raise ValueError("Unsupported confidence method")
    return dict(
        n=n, estimate=float(x.mean()), lower=float(a), upper=float(b), method=method, level=q.level
    )


def _pairs(
    q: StatsRequest, df: pl.DataFrame, method: str, infer: bool, warnings: list[str]
) -> list[Record]:
    if len(q.columns) < 2:
        raise ValueError("Select at least two columns")
    funcs = {"pearson": st.pearsonr, "spearman": st.spearmanr, "kendall": st.kendalltau}
    if method not in funcs:
        raise ValueError("Unknown correlation method")
    pairs = []
    for left, right in combinations(q.columns, 2):
        x, y = df.select(left, right).drop_nulls().to_numpy().T
        item: Record = dict(x=left, y=right, n=len(x), r=None, p=None, ci=None)
        if len(x) < 3 or min(np.ptp(x), np.ptp(y)) == 0:
            warnings.append(
                f"{left} × {right}: constant column or fewer than three pairs. Correlation unavailable."
            )
        else:
            result = funcs[method](x, y)
            item["r"] = float(result.statistic)
            if infer:
                item["p"] = float(result.pvalue)
                if method == "pearson" and len(x) >= 4:
                    item["ci"] = list(map(float, result.confidence_interval(confidence_level=q.level)))
        pairs.append(item)
    tested = [x for x in pairs if x["p"] is not None]
    if tested:
        for row, p in zip(tested, multipletests([x["p"] for x in tested], method=q.correction)[1]):
            row["adjusted_p"] = float(p)
    return pairs


def _test(
    q: StatsRequest, df: pl.DataFrame, method: str, warnings: list[str], assumptions: list[str]
) -> Record:
    paired = method in {"paired", "wilcoxon"}
    if q.group:
        if len(q.columns) != 1 or paired or q.group in q.columns:
            raise ValueError("Grouping requires a single unpaired numeric outcome")
        clean = df.select(q.columns[0], q.group).drop_nulls()
        if clean[q.group].n_unique() > 50:
            raise ValueError("Too many groups")
        groups = clean.partition_by(q.group, maintain_order=True)
        names = [str(g[q.group][0]) for g in groups]
        xs = [g[q.columns[0]].to_numpy() for g in groups]
    else:
        names = q.columns
        cols = df.select(names)
        if paired:
            cols = cols.drop_nulls()
        xs = [cols[name].drop_nulls().to_numpy() for name in names]
    sizes = [len(x) for x in xs]
    if not sizes or not min(sizes):
        raise ValueError("Empty group")
    if method == "shapiro":
        if len(xs) != 1 or not 3 <= sizes[0] <= 5000 or not np.ptp(xs[0]):
            raise ValueError("Shapiro requires a single nonconstant sample of 3–5,000 observations")
        result = st.shapiro(xs[0])
        return dict(statistic=float(result.statistic), p=float(result.pvalue), effect=None, sizes=sizes)
    if len(xs) < 2:
        raise ValueError("At least two groups required")
    if method in {"chi2", "fisher"}:
        if q.group:
            raise ValueError(
                "Contingency analysis requires one count column per category without grouping"
            )
        if len(set(sizes)) > 1 or min(sizes) < 2:
            raise ValueError("Use complete, rectangular contingency count columns")
        table = np.column_stack(xs)
        if (
            np.any(table < 0)
            or np.any(table != np.floor(table))
            or np.any(table.sum(axis=0) == 0)
            or np.any(table.sum(axis=1) == 0)
            or table.sum() > 1e8
        ):
            raise ValueError(
                "Expected nonnegative integer counts with nonzero margins, total ≤ 100 million"
            )
        chi, p, _, expected = st.chi2_contingency(table, correction=False)
        if method == "fisher":
            if table.shape != (2, 2):
                raise ValueError("Fisher requires a 2 × 2 count table")
            stat, p = st.fisher_exact(table)
            if not np.isfinite(stat):
                warnings.append("Odds ratio unbounded. Fisher p-value retained.")
            return dict(
                statistic=float(stat) if np.isfinite(stat) else None,
                p=float(p),
                effect=None,
                effect_method="Odds ratio",
                sizes=sizes,
            )
        if np.any(expected < 5):
            raise ValueError("Expected cells below five. Chi-square approximation not supported.")
        return dict(
            statistic=float(chi),
            p=float(p),
            effect=float(np.sqrt(chi / (table.sum() * (min(table.shape) - 1)))),
            effect_method="Cramér V",
            sizes=sizes,
        )
    if min(sizes) < 2 or np.ptp(np.concatenate(xs)) == 0:
        raise ValueError("Need variation and at least two observations per sample")
    if method in {"student", "welch", "paired", "anova"}:
        assumptions.append(
            "Approximately normal sampling distribution of contrasts. Review Q–Q plots and influential values."
        )
        if method in {"student", "anova"}:
            assumptions.append("Independent groups and equal population variances required.")
        if min(sizes) < 30:
            warnings.append(
                "Sample below 30. Verify normality before interpreting parametric inference."
            )
    extra: Record = {}
    effect = None
    effect_method = None
    if method in {"anova", "kruskal", "levene"}:
        result = {"anova": st.f_oneway, "kruskal": st.kruskal, "levene": st.levene}[method](*xs)
        if method == "anova":
            all_x = np.concatenate(xs)
            effect = float(
                sum(len(t) * (t.mean() - all_x.mean()) ** 2 for t in xs)
                / sum((all_x - all_x.mean()) ** 2)
            )
            effect_method = "Eta squared"
        if method == "kruskal":
            effect = float((result.statistic - len(xs) + 1) / (sum(sizes) - len(xs)))
            effect_method = "Rank eta squared"
    else:
        if len(xs) != 2:
            raise ValueError("Exactly two samples required")
        x, y = xs
        if method in {"student", "welch"}:
            result = st.ttest_ind(x, y, equal_var=method == "student")
            pooled = math.sqrt(sum((len(v) - 1) * v.var(ddof=1) for v in xs) / (sum(sizes) - 2))
            effect = float((x.mean() - y.mean()) / pooled) if pooled else None
            effect_method = "Pooled standardized mean difference"
            extra["mean_difference_ci"] = list(map(float, result.confidence_interval(q.level)))
        elif method in {"paired", "wilcoxon"}:
            d = x - y
            if not np.ptp(d):
                raise ValueError("Paired differences show no variation")
            assumptions.append("Rows are matched pairs with independent, symmetric differences.")
            result = st.ttest_rel(x, y) if method == "paired" else st.wilcoxon(x, y)
            effect = float(d.mean() / d.std(ddof=1))
            effect_method = "Standardized paired mean difference"
            extra.update(
                mean_difference=float(d.mean()),
                rms_difference=float(np.sqrt(np.mean(d**2))),
                bland_altman_limits=(d.mean() + np.array([-1.96, 1.96]) * d.std(ddof=1)).tolist(),
            )
            if method == "paired":
                extra["mean_difference_ci"] = list(map(float, result.confidence_interval(q.level)))
        elif method == "mannwhitney":
            result = st.mannwhitneyu(x, y, alternative="two-sided")
            effect = float(2 * result.statistic / (len(x) * len(y)) - 1)
            effect_method = "Rank-biserial correlation"
        elif method == "ks":
            result = st.ks_2samp(x, y)
            effect = float(st.wasserstein_distance(x, y))
            effect_method = "Wasserstein distance"
            assumptions.append("Continuous distributions. Ties can affect the KS p-value.")
        else:
            raise ValueError("Unknown statistical test")
    return dict(
        statistic=float(result.statistic),
        p=float(result.pvalue),
        effect=effect,
        effect_method=effect_method,
        sizes=sizes,
        group_labels=names,
        **extra,
    )


def _run(action: str, q: StatsRequest) -> Record:
    default = {"summary": "descriptive", "confidence": "t", "correlation": "pearson", "test": "welch"}
    if action not in default:
        raise ValueError("Unsupported scientific calculation")
    method = default[action] if q.method == "auto" else q.method
    if q.dataset_id in catalog.clinical:
        raise ValueError(
            "Review clinical summaries in Benchmarks. Mixed visits and outcome units cannot be pooled."
        )
    if q.dataset_id == catalog.PUBLIC_ID and action not in {"summary", "correlation"}:
        raise ValueError(
            "Bibliographic counts are a fixed census. Use annual leave-one-paper-out sensitivity in Uncertainty."
        )
    df = frame(q.dataset_id)
    meta = dataset(q.dataset_id)
    if not set(q.columns) <= set(meta["numeric_columns"]) or len(set(q.columns)) != len(q.columns):
        raise ValueError("Select distinct numeric columns")
    if q.group and q.group not in df.columns:
        raise ValueError("Unknown grouping column")
    if q.group and action != "test":
        raise ValueError("Grouping is supported for statistical tests")
    units = {name: meta["units"].get(name) for name in q.columns}
    roles: dict[str, str] = meta.get("roles", {})
    measures = {roles[k] for k in ("metric", "lower", "upper") if k in roles}
    unit_field = roles.get("unit")
    if unit_field and measures.intersection(q.columns):
        for name in measures.intersection(q.columns):
            # Do not infer the unit of an unlabelled measurement from another row.
            labels = df[unit_field].filter(df[name].is_not_null())
            if labels.null_count() or labels.n_unique() > 1:
                raise ValueError(
                    f"{name}: mixed or missing units in {unit_field}. Review the source table."
                )
            if len(labels):
                units[name] = labels[0]
    if action == "test" and len(set(units.values())) > 1:
        raise ValueError("Convert measurements to matching units before testing")
    if (
        "unit" in df.columns
        and df["unit"].drop_nulls().n_unique() > 1
        and set(q.columns) & {"value", "measurement"}
    ):
        raise ValueError("Mixed measurement units. Audit before comparing.")
    warnings = []
    assumptions = []
    missing = {name: df[name].null_count() for name in q.columns + ([q.group] if q.group else [])}
    if any(missing.values()):
        if q.missing == "raise" or method in {"chi2", "fisher"}:
            raise ValueError("Missing values under strict policy or incomplete count table")
        warnings.append(
            "Missing values omitted per column or aligned pair. This may bias estimates if missingness is informative."
        )
    demo = meta["category"] == "Software demo"
    if demo:
        if action not in {"summary", "correlation"}:
            raise ValueError("The fixed geometry demo supports descriptive analysis only")
        warnings.append("Software demo using deterministic grid counts. No clinical data.")
    curated = (
        demo
        or q.dataset_id in catalog.catalog()
        or q.dataset_id in catalog.measurements
        or q.dataset_id in {"protein-properties", catalog.PUBLIC_ID, catalog.AUDIT_ID}
    )
    aggregate = bool(roles.keys() & {"lower", "upper", "denominator", "year"})
    if aggregate:
        warnings.append(
            "Mapped summaries or repeated visits. Row descriptions do not estimate a pooled "
            "participant outcome. Cross-row inference and standard errors withheld."
        )
        if action == "confidence" and method == "wilson" and len(q.columns) == 2:
            if (
                q.columns != [roles.get("metric"), roles.get("denominator")]
                or meta.get("preset") != "counts"
            ):
                raise ValueError(
                    "Wilson intervals require the counts preset and a mapped event count and denominator, in order."
                )
        elif action in {"test", "confidence"}:
            raise ValueError(
                "Cannot infer independent samples from aggregate summaries or repeated visits."
            )
    infer = q.independent and not (curated or aggregate)
    if action in {"confidence", "test", "correlation"}:
        if infer:
            assumptions.append(
                "Independent sampling attested by analyst. This cannot be verified from the table alone."
            )
        elif action == "correlation":
            warnings.append(
                "Descriptive associations only. Independence unconfirmed or rows share a cohort. Inferential p-values and intervals withheld."
            )
        elif not (action == "confidence" and method == "wilson" and len(q.columns) == 2):
            raise ValueError(
                "Independent sampling must be confirmed. Curated endpoints and reference components cannot be treated as independent samples."
            )
    output: Record = dict(
        dataset_id=q.dataset_id,
        source=meta["source"],
        version=meta["version"],
        sha256=meta["sha256"],
        method=method,
        level=q.level,
        missing=missing,
        warnings=warnings,
        assumptions=assumptions,
        units=units,
        classification=meta["classification"] if demo else "Derived mathematical measurements",
    )
    if q.dataset_id == catalog.PUBLIC_ID:
        warnings.append(
            "One row per publication ID. Counts exclude unattributed records. No independent sampling or disease-specific interpretation."
        )
    if action == "summary":
        if method != "descriptive":
            raise ValueError("Use descriptive or auto for summary")
        output["columns"] = {
            name: describe(df[name].drop_nulls().to_numpy(), missing[name]) for name in q.columns
        }
        if not infer:
            for item in output["columns"].values():
                if "sem" in item:
                    item["sem"] = None
            warnings.append(
                "Standard errors withheld. Independently sampled observations have not been established."
            )
        assumptions.append(
            "Descriptive statistics of rows, not individual participants. CV requires ratio-scale data with a meaningful zero."
        )
        for name, stats in output["columns"].items():
            if stats["count"] < 2:
                warnings.append(f"{name}: fewer than two observations. Sample dispersion unavailable.")
            elif stats["std"] == 0:
                warnings.append(f"{name}: constant values. Standardized shape measures undefined.")
    elif action == "confidence":
        if method == "wilson" and len(q.columns) == 2:
            if curated and q.columns != ["events", "n"]:
                raise ValueError("Use events and n in that order for published proportions")
            assumptions.append(
                "Each row is a separate binomial estimate. Within-row trials assumed independent. Never pool these intervals."
            )
            intervals = []
            for i, (a, b) in enumerate(df.select(q.columns).iter_rows()):
                if a is None or b is None:
                    continue
                if int(a) != a or int(b) != b or b > 1e8:
                    raise ValueError("Integer event counts and denominators ≤ 100 million required")
                lo, hi = interval(int(a), int(b), q.level, "wilson")
                intervals.append(
                    dict(
                        column=q.columns[0],
                        label=df["label"][i] if "label" in df.columns else str(i + 1),
                        row=i + 1,
                        n=b,
                        estimate=a / b,
                        lower=lo / 100,
                        upper=hi / 100,
                        level=q.level,
                        method=method,
                    )
                )
            if not intervals:
                raise ValueError("No complete event and denominator pairs")
            output["intervals"] = intervals
        else:
            assumptions.append(
                {
                    "t": "Approximately normal iid observations or adequate sample size.",
                    "normal": "Large-sample normal approximation using sample standard error.",
                    "bootstrap": "Seeded percentile bootstrap of the mean, 2,000 resamples. Resamples are not new observations.",
                    "wilson": "Binary independent trials with constant event probability.",
                }.get(method, "")
            )
            output["intervals"] = [
                dict(column=name, **_confidence(df[name].drop_nulls().to_numpy(), q, method))
                for name in q.columns
            ]
        if min(x["n"] for x in output["intervals"]) < 30:
            warnings.append("Small sample. Bounds can be sensitive to distributional assumptions.")
    elif action == "correlation":
        output["pairs"] = _pairs(q, df, method, infer, warnings)
        output["correction"] = q.correction
        if infer:
            assumptions.append(
                "Two-sided tests with multiplicity correction across defined pairs. Pearson inference assumes bivariate normality. Rank p-values may be approximate."
            )
    else:
        if all(v is None for v in units.values()):
            warnings.append(
                "No unit metadata. Confirm compatible scales before interpreting comparisons."
            )
        output.update(_test(q, df, method, warnings, assumptions))
    return output


def call(action: str, **params: Any) -> Record:
    """Validate a shared request, returning only finite JSON values or a structured input error."""
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            result = (
                audit(AuditRequest.model_validate(params))
                if action == "audit"
                else _run(action, StatsRequest.model_validate(params))
            )
        json.dumps(result, allow_nan=False)
        return result
    except (ArithmeticError, np.linalg.LinAlgError) as exc:
        raise ValueError(
            "Calculation undefined or exceeds numerical precision. Check scale, variation and sample size."
        ) from exc
