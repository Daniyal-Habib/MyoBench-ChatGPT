"""The synchronous local boundary shared by all installed clients."""

from typing import Any, Literal, overload

from . import jobs, storage
from .catalog import PUBLIC_ID, catalog, clinical, studies, digest, genes, review
from .contracts import ACTIONS, ImportRequest, ModelAuditRequest, ReproduceRequest
from .evaluation import compare, evaluate
from .schema import Config
from .statistics import pareto


def reproduce(
    report_id: str, level: float = 0.95, method: str = "wilson", assume_normal: bool = False
) -> dict:
    """Return a provenance-linked reproduction of a published aggregate extract."""
    from .verification import critic, reference, safety

    if report_id in clinical:
        from .clinical import clinical_result

        return clinical_result(clinical[report_id], level, assume_normal)
    if assume_normal:
        raise ValueError("The normality assumption applies only to clinical means")
    r = catalog().get(report_id)
    if r is None:
        raise ValueError("Unknown published report")
    cfg = Config.model_validate(dict(dataset_ids=[report_id], level=level, method=method))
    data = evaluate(r, cfg)
    audit = safety(r, reference(r, review(r)), data, critic(r, cfg))
    data["warnings"] = audit["warnings"] + audit["veto"]
    if any(
        "independent verification" in x or "unsupported result" in x or "hash mismatch" in x
        for x in audit["veto"]
    ):
        raise ValueError("Arithmetic or source verification failed")
    for row, raw in zip(data["rows"], r.rows):
        diff = row["delta"]
        row.update(
            absolute_difference=None if diff is None else abs(diff),
            relative_difference=None if diff is None or not row["reported"] else diff / row["reported"],
            tolerance_pp=0.5 * 10**-raw.digits * (100 if r.unit == "fraction" else 1),
            status="Reproduction mismatch"
            if row["match"] is False or row["interval_match"] is False
            else "Verified"
            if row["match"]
            else "Partially verified"
            if row["ci"]
            else "Insufficient data",
        )
    fields = ("title", "year", "authors", "pmid", "doi", "retrieved")
    data["summary"].update(
        source_completeness=sum(bool(r.source_meta.get(i)) for i in fields) / len(fields),
        evidence_coverage=data["summary"]["verified"] / len(r.rows),
    )
    return data | dict(
        classification={
            "inputs": review(r)["type"],
            "reported": "Reported experimental observations",
            "reproduced": "Reproduced statistical results",
            "prediction": "Published computational results",
            "ci": "Calculated binomial estimate",
            "missing": "Unavailable inputs",
        },
        source=r.model_dump(),
        review=review(r),
        audit=audit,
        sha256=digest(r.model_dump()),
        formula="100 × events / n. Intervals are binomial estimates in percent. Delta is reproduced minus published in percentage points.",
    )


def reliability(report_id: str) -> dict:
    """Audit one fixed report without deriving missing endpoints or pooling groups."""
    result = reproduce(report_id)
    summary = {k: result[k] for k in ("id", "summary", "warnings", "source", "sha256")}
    if result.get("kind") == "clinical":
        summary["endpoints"] = result["rows"]
    return summary


@overload
def call(
    action: Literal["genes", "studies", "datasets", "versions", "experiments", "events", "batch"],
    /,
    **params: Any,
) -> list[dict]: ...
@overload
def call(
    action: Literal[
        "gene",
        "study",
        "dataset",
        "rows",
        "quality",
        "preview",
        "import",
        "summary",
        "confidence",
        "test",
        "correlation",
        "audit",
        "model_audit",
        "reproduce",
        "reliability",
        "compare",
        "pareto",
        "settings",
        "save_settings",
        "experiment",
        "run",
        "duplicate",
        "create",
        "cancel",
        "rename",
        "archive",
        "delete",
        "delivery_brief",
        "delivery_audit",
    ],
    /,
    **params: Any,
) -> dict: ...
@overload
def call(action: str, /, **params: Any) -> dict | list: ...
def call(action: str, /, **params: Any) -> dict | list:
    """Validate and execute one documented service operation locally."""
    storage.init()
    if action in ("delivery_brief", "delivery_audit"):
        from . import delivery_records

        return delivery_records.audit() if action == "delivery_audit" else delivery_records.ai_brief()
    if action == "genes":
        return [g.model_dump() for g in genes.values()]
    if action == "gene":
        gene = genes.get(params["symbol"].upper())
        if not gene:
            raise ValueError("Unknown gene")
        return gene.model_dump()
    if action == "studies":
        return [r.model_dump() for r in studies().values()]
    if action == "study":
        study = studies().get(params["report_id"])
        if not study:
            raise ValueError("Unknown study")
        return study.model_dump()
    if action == "model_audit":
        from .model_audit import audit_model

        return audit_model(ModelAuditRequest.model_validate(params))
    if action in ACTIONS:
        params = ACTIONS[action].model_validate(params).model_dump()
    if action == "reliability":
        return reliability(ReproduceRequest.model_validate(params).report_id)
    if action == "reproduce":
        return reproduce(**params)
    if action in ("compare", "pareto"):
        from itertools import combinations

        reports = catalog()
        ids = params["report_ids"]
        if action == "compare":
            if not set(ids) <= studies().keys():
                raise ValueError("Unknown study")
            return dict(
                reports=[reproduce(i, params["level"], params["method"]) for i in ids],
                checks=[
                    compare(reports[i], reports[j], params["level"])
                    if i in reports and j in reports
                    else dict(
                        left=i,
                        right=j,
                        blocked_by=[
                            "Clinical summaries require matched units, estimands, visits and independent cohorts. Source summaries only."
                        ],
                        tests=[],
                        interpretation="Side by side only. No pooled analysis.",
                    )
                    for i, j in combinations(ids, 2)
                ],
            )
        dims = params["dimensions"]
        if ids == [PUBLIC_ID]:
            from .public_data import annual_frontier

            return annual_frontier(dims, params["directions"], params["tolerance"])
        if set(dims) & {"publications", "records", "largest_share"} or PUBLIC_ID in ids:
            raise ValueError("Separate publication coverage and benchmark objectives")
        if set(ids) & clinical.keys():
            raise ValueError("Clinical summaries cannot be ranked with rate reporting metrics")
        if set(dims) & {"latency_ms", "throughput", "peak_mb"}:
            if not set(dims) <= {"latency_ms", "throughput", "peak_mb"}:
                raise ValueError("Separate software measurements from reporting dimensions")
            from .performance import profiles

            available = {x["id"]: x for x in profiles()}
            if not set(ids) <= available.keys():
                raise ValueError("Use profiler IDs only for performance analysis")
            cards = [
                {k: available[i][k] for k in ("id", "latency_ms", "throughput", "peak_mb")} for i in ids
            ]
        else:
            if len(ids) > 1 and set(dims) & {"ece", "brier", "rounding_mae_pp"}:
                if not set(ids) <= reports.keys():
                    raise ValueError("Unknown published report")

                # Repetition errors are comparable only for identical observation tables.
                def cohort_key(identifier: str) -> tuple:
                    r = reports[identifier]
                    return (
                        r.gene,
                        r.modality,
                        r.cohort,
                        r.method,
                        r.time,
                        r.unit,
                        r.source_meta.get("evaluation_set"),
                        r.source_meta.get("normalization"),
                        tuple(sorted((x.label, x.events, x.n, x.digits) for x in r.rows)),
                    )

                if len({cohort_key(i) for i in ids}) != 1 or not all(
                    reports[ids[0]].source_meta.get(k) for k in ("evaluation_set", "normalization")
                ):
                    raise ValueError(
                        "Accuracy requires the same documented evaluation set, observations, method, normalization and reporting precision."
                    )
            cards = [dict(id=i, **reproduce(i)["summary"]) for i in ids]
        return dict(cards=cards, **pareto(cards, dims, params["directions"], params["tolerance"]))
    if action in ("settings", "save_settings"):
        return jobs.settings(**params)
    if action in ("datasets", "dataset", "rows", "versions", "quality", "preview", "import"):
        from . import datasets

        if action == "import":
            params = ImportRequest.model_validate(params).model_dump()
        if action == "quality":
            key = params["dataset_id"]
            profile = datasets.call("quality", dataset_id=key)
            assert isinstance(profile, dict)
            meta = datasets.dataset(key)
            # Older persisted quality records predate the role and percentage fields.
            for column in profile["columns"].values():
                column["missing_percent"] = 100 * column["missing"] / profile["row_count"]
            return profile | {
                "dataset_id": key,
                "name": meta["name"],
                "version": meta["version"],
                "source": meta["source"],
                "license": meta["license"],
                "sha256": meta["sha256"],
                "analytical_sha256": meta.get("analytical_sha256"),
                "classification": meta["classification"],
                "verification": meta.get("verification"),
                "roles": meta.get("roles", {}),
                "preset": meta.get("preset", "custom"),
                "units": meta.get("units", {}),
                "numeric_columns": meta["numeric_columns"],
            }
        return datasets.call(action, **params)
    if action in ("summary", "confidence", "correlation", "test", "audit"):
        from . import analysis

        return analysis.call(action, **params)
    if action in (
        "experiments",
        "batch",
        "experiment",
        "events",
        "run",
        "duplicate",
        "create",
        "cancel",
        "rename",
        "archive",
        "delete",
    ):
        return jobs.dispatch(action, **params)
    raise ValueError("Unknown service operation")
