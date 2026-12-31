"""Typer command-line interface. Put --json before the command for machine-readable output."""

import json
import subprocess
import sys
import time
from contextlib import nullcontext
from functools import wraps
from pathlib import Path
from typing import Any, Callable

import typer
from rich.console import Console

from .catalog import ROOT, dump, register
from .contracts import ExperimentRequest
from .exports import render, render_quality
from .service import call

app = typer.Typer(no_args_is_help=True, pretty_exceptions_enable=False)
genes, datasets, stats, benchmarks, experiments, reports, delivery = [
    typer.Typer(no_args_is_help=True) for _ in range(7)
]
for name, group in zip(
    ("genes", "datasets", "stats", "benchmarks", "experiments", "reports", "delivery"),
    (genes, datasets, stats, benchmarks, experiments, reports, delivery),
):
    app.add_typer(group, name=name)


@app.callback()
def main(
    ctx: typer.Context,
    json_output: bool = typer.Option(
        False, "--json", help="Print compact JSON instead of formatted output."
    ),
) -> None:
    """MyoBench • local retrospective research workbench."""
    ctx.obj = json_output


def command(group: typer.Typer, name: str) -> Callable:
    """Give every command the same error envelope and nonzero failure status."""

    def decorate(fn: Callable) -> Callable:
        @wraps(fn)
        def run_command(ctx: typer.Context, *args: Any, **kwargs: Any) -> None:
            try:
                console = Console(stderr=True)
                manager = (
                    console.status("Working locally…")
                    if console.is_terminal and not ctx.obj and name not in ("start", "mcp", "audit-server")
                    else nullcontext()
                )
                with manager:
                    data = fn(ctx, *args, **kwargs)
                if data is not None:
                    if ctx.obj:
                        typer.echo(dump(data))
                    else:
                        Console().print_json(dump(data))
            except (ValueError, KeyError, OSError, RuntimeError, TypeError, ImportError) as exc:
                typer.echo(dump({"error": type(exc).__name__, "detail": str(exc)[:800]}), err=True)
                raise typer.Exit(1) from exc

        return group.command(name)(run_command)

    return decorate


@command(app, "start")
def start(ctx: typer.Context) -> None:
    """Start the local application from a source checkout on any supported OS."""
    launcher = ROOT / "scripts" / "run.py"
    if not launcher.is_file():
        raise ValueError("Start the web app from a MyoBench source checkout")
    raise typer.Exit(subprocess.call([sys.executable, str(launcher)], cwd=ROOT))


@command(app, "doctor")
def doctor(ctx: typer.Context) -> dict:
    """Check the registry, local database, dependencies and web build."""
    return {
        "settings": call("settings"),
        "genes": len(call("genes")),
        "python": sys.version,
        "web": (ROOT / "web/out/index.html").exists(),
    }


@command(app, "mcp")
def mcp(
    ctx: typer.Context,
    audit_only: bool = typer.Option(False, "--audit-only", help="Expose only the brief and counts."),
) -> None:
    """Run the local stdio MCP server. Use --audit-only for a read-only record audit."""
    from .mcp_server import audit_mcp, mcp

    server = audit_mcp if audit_only else mcp
    server.run(transport="stdio")


@command(delivery, "brief")
def delivery_brief(ctx: typer.Context) -> dict:
    """Read the scoped workflow and tool contract for external AI clients."""
    return call("delivery_brief")


@command(delivery, "audit")
def delivery_audit(ctx: typer.Context) -> dict:
    """Count local records and check packet integrity without printing sensitive fields."""
    return call("delivery_audit")


@command(delivery, "audit-server")
def delivery_audit_server(ctx: typer.Context) -> None:
    """Serve only the audit and scope on loopback port 8000, with no workspace or write routes."""
    import uvicorn

    uvicorn.run("myobench.api:audit_app", host="127.0.0.1", port=8000, access_log=False)


@command(genes, "list")
def list_genes(ctx: typer.Context) -> list:
    return call("genes")


@command(genes, "show")
def show_gene(ctx: typer.Context, symbol: str) -> dict:
    return call("gene", symbol=symbol)


@command(datasets, "list")
def list_datasets(ctx: typer.Context) -> list:
    return call("datasets")


@command(datasets, "inspect")
def inspect(ctx: typer.Context, dataset_id: str) -> dict:
    return call("dataset", dataset_id=dataset_id)


@command(datasets, "validate")
def validate(ctx: typer.Context, dataset_id: str) -> dict:
    return call("quality", dataset_id=dataset_id)


@command(datasets, "quality")
def quality(
    ctx: typer.Context, dataset_id: str, format: str = "json", output: Path | None = None
) -> dict:
    """Inspect the dataset quality audit or export it to a new JSON or CSV file."""
    audit = call("quality", dataset_id=dataset_id)
    if output is None and format == "json":
        return audit
    if output is None:
        raise ValueError("Specify --output to save a CSV quality report")
    data = render_quality(audit, format)
    with output.open("xb") as f:
        f.write(data)
    return {"path": str(output), "bytes": len(data)}


@command(datasets, "import")
def load(
    ctx: typer.Context,
    path: Path,
    source: str = typer.Option(...),
    license: str = typer.Option(...),
    name: str = "",
    version: str = "1.0",
    category: str = "General",
    mapping: str = "{}",
    units: str = "{}",
    parent_id: str | None = None,
    types: str = typer.Option("{}", help="JSON mapping of final column names to number or text."),
    roles: str = typer.Option("{}", help="JSON mapping of roles to final column names."),
    preset: str = typer.Option("custom", help="custom, estimate_ci, counts or longitudinal."),
) -> dict:
    """Import a local aggregate table with explicit provenance and optional JSON maps."""
    if path.stat().st_size > 16_000_000:
        raise ValueError("File exceeds 16 MB")
    staged = call("preview", filename=path.name, data=path.read_bytes())
    return call(
        "import",
        token=staged["token"],
        name=name or path.stem,
        source=source,
        license=license,
        version=version,
        category=category,
        mapping=json.loads(mapping),
        units=json.loads(units),
        parent_id=parent_id,
        types=json.loads(types),
        roles=json.loads(roles),
        preset=preset,
    )


@command(stats, "summary")
def summary(ctx: typer.Context, dataset_id: str, columns: list[str] = typer.Argument(None)) -> dict:
    return call(
        "summary",
        dataset_id=dataset_id,
        columns=columns or call("dataset", dataset_id=dataset_id)["numeric_columns"],
    )


@command(stats, "confidence")
def confidence(
    ctx: typer.Context,
    dataset_id: str,
    columns: list[str] = typer.Argument(None),
    method: str = "auto",
    level: float = 0.95,
    independent: bool = False,
) -> dict:
    """Set --independent only after verifying the sampling assumptions."""
    return call(
        "confidence",
        dataset_id=dataset_id,
        columns=columns or call("dataset", dataset_id=dataset_id)["numeric_columns"],
        method=method,
        level=level,
        independent=independent,
    )


@command(stats, "model-audit")
def model_audit(
    ctx: typer.Context,
    dataset_id: str,
    observed: str,
    predicted: str,
    unit: str = typer.Option(...),
    endpoint: str = typer.Option(...),
    locator: str = typer.Option(...),
    confirmed: bool = False,
) -> dict:
    """Check existing aggregate pairs. Confirm one published series, scale and endpoint."""
    return call(
        "model_audit",
        dataset_id=dataset_id,
        observed=observed,
        predicted=predicted,
        unit=unit,
        endpoint=endpoint,
        locator=locator,
        confirmed=confirmed,
    )


@command(stats, "audit")
def audit(ctx: typer.Context, dataset_id: str, unit: str | None = None) -> dict:
    return call("audit", dataset_id=dataset_id, unit=unit)


@command(benchmarks, "reliability")
def reliability(ctx: typer.Context, report_id: str) -> dict:
    """Read the source-linked audit and any published endpoint summaries by visit."""
    return call("reliability", report_id=report_id)


@command(benchmarks, "reproduce")
def reproduce(
    ctx: typer.Context,
    report_id: str,
    method: str = "wilson",
    level: float = 0.95,
    assume_normal: bool = False,
) -> dict:
    return call(
        "reproduce", report_id=report_id, method=method, level=level, assume_normal=assume_normal
    )


@command(benchmarks, "coverage")
def citation_coverage(ctx: typer.Context, objective: str = "publications") -> dict:
    """Inspect annual LNPDB publication or record coverage and citation concentration."""
    if objective not in {"records", "publications"}:
        raise ValueError("Use records or publications")
    return call("pareto", report_ids=["lnpdb-coverage"], dimensions=[objective, "largest_share"])


@command(benchmarks, "compare")
def compare(ctx: typer.Context, report_ids: list[str]) -> dict:
    return call("compare", report_ids=report_ids)


@command(benchmarks, "import")
def register_benchmark(
    ctx: typer.Context,
    path: Path,
    source: str = typer.Option(...),
    license: str = typer.Option(...),
    reviewer: str = typer.Option(...),
    attest: bool = False,
) -> dict:
    """Register a published aggregate after manual review of the source and rights."""
    return register(path, source, license, reviewer, attest).model_dump()


@command(experiments, "list")
def list_experiments(ctx: typer.Context) -> list:
    return call("experiments")


@command(experiments, "create")
def create(ctx: typer.Context, name: str, kind: str, params: str) -> dict:
    """Save a draft using a JSON parameter object."""
    return call("create", name=name, kind=kind, params=json.loads(params))


@command(experiments, "import")
def load_experiment(ctx: typer.Context, path: Path) -> dict:
    """Restore a saved JSON configuration as a draft. Recompute rather than trusting external results."""
    if path.stat().st_size > 32_000_000:
        raise ValueError("Experiment file too large")
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    config = ExperimentRequest.model_validate(
        {k: v for k, v in data.items() if k in ExperimentRequest.model_fields}
    )
    return call("create", **config.model_dump())


@command(experiments, "run")
def run(ctx: typer.Context, experiment_id: str) -> dict:
    """Wait for completion and return the persisted experiment."""
    job = call("run", experiment_id=experiment_id)
    while job["status"] in ("queued", "running"):
        time.sleep(0.12)
        job = call("experiment", experiment_id=job["id"])
    if job["status"] != "completed":
        raise ValueError(job.get("error") or job["status"])
    return job


@command(reports, "export")
def export(
    ctx: typer.Context, experiment_id: str, format: str = "pdf", output: Path | None = None
) -> dict:
    """Write a new PDF, Markdown (md), HTML, JSON or CSV report."""
    data = render(call("experiment", experiment_id=experiment_id), format)
    path = output or Path(f"myobench-{experiment_id}.{format}")
    with path.open("xb") as f:
        f.write(data)
    return {"path": str(path), "bytes": len(data)}


if __name__ == "__main__":
    app()
