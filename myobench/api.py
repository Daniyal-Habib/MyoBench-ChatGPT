"""Loopback REST service and single-origin static web app. Start via ./run.sh."""

import asyncio
import logging
import re
import time
import uuid
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Annotated, Any, Literal

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import contracts as c
from . import __version__, exports, storage
from .catalog import ROOT, dump
from .delivery_records import DeliveryAudit
from .schema import ID
from .service import call

logger = logging.getLogger("myobench.api")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    await run_in_threadpool(storage.init)
    yield


app = FastAPI(
    title="MyoBench local API",
    version=__version__,
    description="Offline retrospective measurements. Source excerpts and imported values are not treatment recommendations.",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
)
router = APIRouter(prefix="/api/v1")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


# Separate ASGI app so a restricted HTTP client cannot reach writes or the
# static workspace by guessing a path omitted from the OpenAPI document.
audit_app = FastAPI(
    title="MyoBench local record audit",
    version=__version__,
    openapi_url="/api/v1/delivery/audit/openapi.json",
    docs_url=None,
    redoc_url=None,
    servers=[{"url": "http://127.0.0.1:8000"}],
    lifespan=lifespan,
)
audit_app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


def problem(req: Request, status: int, message: str) -> JSONResponse:
    return JSONResponse({"detail": message, "request_id": req.state.request_id}, status_code=status)


@app.exception_handler(ValueError)
@app.exception_handler(RequestValidationError)
@audit_app.exception_handler(ValueError)
@audit_app.exception_handler(RequestValidationError)
async def validation(req: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, (ValidationError, RequestValidationError)):
        message = " / ".join(".".join(map(str, x["loc"])) + " " + x["msg"] for x in exc.errors()[:4])
    else:
        message = str(exc)[:500]
    return problem(req, 404 if "not found" in message.lower() else 422, message)


@app.exception_handler(HTTPException)
async def http_error(req: Request, exc: HTTPException) -> JSONResponse:
    return problem(req, exc.status_code, str(exc.detail))


@app.middleware("http")
@audit_app.middleware("http")
async def guard(req: Request, call_next: Any) -> Response:
    """Block cross-origin browser requests and unbounded request bodies."""
    uid = req.state.request_id = str(uuid.uuid4())
    origin = req.headers.get("origin")
    size = req.headers.get("content-length", "")
    started = time.monotonic()
    if (origin and origin != f"{req.url.scheme}://{req.headers.get('host')}") or req.headers.get(
        "sec-fetch-site"
    ) == "cross-site":
        response = problem(req, 403, "Only same-origin local requests are allowed")
    elif req.method in ("POST", "PUT", "PATCH") and (
        not size.isdigit() or len(size) > 9 or int(size) > 16_100_000
    ):
        response = problem(req, 413, "Provide a bounded request under 16 MB")
    else:
        try:
            response = await call_next(req)
        except Exception as exc:
            logger.error(dump(dict(request_id=uid, exception=type(exc).__name__)))
            response = problem(
                req, 500, "Local operation failed. Check the server log with this request ID."
            )
    response.headers.update(
        {
            "X-Request-ID": uid,
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
        }
    )
    if req.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        logger.info(
            dump(
                dict(
                    request_id=uid,
                    route=getattr(req.scope.get("route"), "path", "unknown"),
                    status=response.status_code,
                    ms=round(1000 * (time.monotonic() - started), 2),
                )
            )
        )
    return response


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "version": app.version}


@router.get("/genes")
def genes() -> list:
    return call("genes")


@router.get("/genes/{symbol}")
def gene(symbol: str) -> dict:
    return call("gene", symbol=symbol)


@router.get("/genes/{symbol}/references")
def references(symbol: str) -> dict:
    """Include identifiers, transcript versions and source links."""
    return gene(symbol)


@router.get("/studies")
def studies() -> list:
    return call("studies")


@router.get("/studies/{report_id}")
def study(report_id: ID) -> dict:
    return call("study", report_id=report_id)


@router.get(
    "/examples/grid-counts.csv",
    response_class=Response,
    responses={200: {"content": {"text/csv": {"schema": {"type": "string"}}}}},
)
def sample_csv() -> Response:
    """Download the built-in non-biological demo without creating an import."""
    from .sample import sample_bytes

    return Response(
        sample_bytes(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="myobench-demo-grid-counts.csv"'},
    )


@router.get("/datasets")
def datasets() -> list:
    return call("datasets")


@router.post("/datasets/preview")
def preview(file: UploadFile) -> dict:
    """Stage and validate a local table. Confirm the resulting token via /datasets/import."""
    data = file.file.read(16_000_001)
    if len(data) > 16_000_000:
        raise HTTPException(413, "File exceeds 16 MB")
    return call("preview", filename=file.filename or "", data=data)


@router.post("/datasets/import", status_code=201)
def import_table(body: c.ImportRequest) -> dict:
    """Import an immutable version. Assign roles and units using the final column names."""
    return call("import", **body.model_dump())


@router.get("/datasets/{dataset_id}")
def dataset(dataset_id: ID) -> dict:
    return call("dataset", dataset_id=dataset_id)


@router.get("/datasets/{dataset_id}/rows")
def rows(
    dataset_id: ID,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=1000)] = 50,
    search: str = "",
    sort: str = "",
    desc: bool = False,
) -> dict:
    return call(
        "rows", dataset_id=dataset_id, offset=offset, limit=limit, search=search, sort=sort, desc=desc
    )


@router.get("/datasets/{dataset_id}/quality")
def quality(dataset_id: ID) -> dict:
    """Inspect column roles, omissions and duplicates for one immutable version."""
    return call("quality", dataset_id=dataset_id)


@router.get(
    "/datasets/{dataset_id}/quality/export",
    response_class=Response,
    responses={
        200: {
            "description": "Per-column CSV or the full quality record as JSON",
            "content": {
                "text/csv": {"schema": {"type": "string"}},
                "application/json": {"schema": {"type": "object"}},
            },
        }
    },
)
def export_quality(dataset_id: ID, format: Literal["csv", "json"] = "csv") -> Response:
    """Download a quality audit with source, hashes, units and missingness. No data rows."""
    return Response(
        exports.render_quality(quality(dataset_id), format),
        media_type=exports.MIME[format],
        headers={"Content-Disposition": f'attachment; filename="{dataset_id}-quality.{format}"'},
    )


@router.get("/datasets/{dataset_id}/versions")
def versions(dataset_id: ID) -> list:
    return call("versions", dataset_id=dataset_id)


@router.get("/datasets/{dataset_id}/export", response_class=StreamingResponse)
def export_dataset(
    dataset_id: ID,
    format: Literal["csv", "json"] = "csv",
    search: str = "",
    sort: str = "",
    desc: bool = False,
) -> StreamingResponse:
    """Stream filtered rows in bounded pages. CSV cells are neutralized for spreadsheets."""
    first = rows(dataset_id, 0, 1000, search, sort, desc)

    def chunks() -> Iterator[str]:
        page = first
        offset = 0
        yield exports.csv_line(page["columns"]) if format == "csv" else "["
        while page["rows"]:
            block = []
            for row in page["rows"]:
                block.append(
                    exports.csv_line([row.get(k) for k in page["columns"]])
                    if format == "csv"
                    else ("," if offset else "") + dump(row)
                )
                offset += 1
            yield "".join(block)
            if offset >= page["total"]:
                break
            page = rows(dataset_id, offset, 1000, search, sort, desc)
        if format == "json":
            yield "]"

    return StreamingResponse(
        chunks(),
        media_type=exports.MIME[format],
        headers={"Content-Disposition": f'attachment; filename="{dataset_id}.{format}"'},
    )


@router.post("/measurements/audit")
def audit(body: c.AuditRequest) -> dict:
    return call("audit", **body.model_dump())


@router.post("/statistics/model-audit")
def model_audit(body: c.ModelAuditRequest) -> dict:
    """Audit fixed, already-paired predictions and observations for one published endpoint."""
    return call("model_audit", **body.model_dump())


@router.post("/statistics/summary")
def summary(body: c.StatsRequest) -> dict:
    return call("summary", **body.model_dump())


@router.post("/statistics/confidence")
def confidence(body: c.StatsRequest) -> dict:
    """Choose t, normal, bootstrap or Wilson. Confirm sampling assumptions explicitly."""
    return call("confidence", **body.model_dump())


@router.post("/statistics/correlation")
def correlation(body: c.StatsRequest) -> dict:
    return call("correlation", **body.model_dump())


@router.post("/statistics/test")
def test(body: c.StatsRequest) -> dict:
    return call("test", **body.model_dump())


@router.post("/benchmarks/reproduce")
def reproduce(body: c.ReproduceRequest) -> dict:
    """Check binomial rates or audit clinical summaries. Only use assume_normal for eligible cohort means. Reported levels are preserved."""
    return call("reproduce", **body.model_dump())


@router.post("/benchmarks/compare")
def compare(body: c.CompareRequest) -> dict:
    return call("compare", **body.model_dump())


@router.post("/benchmarks/pareto")
def pareto(body: c.ParetoRequest) -> dict:
    """Separate reporting or software objectives. For lnpdb-coverage alone use publications, records or largest_share to compare years."""
    return call("pareto", **body.model_dump())


audit_router = APIRouter(prefix="/api/v1/delivery")


@audit_router.get("/ai-brief", operation_id="get_delivery_ai_brief")
def delivery_brief() -> dict:
    """Read scope, privacy limits and the read-only tool contract for external AI clients."""
    return call("delivery_brief")


@audit_router.get("/audit", operation_id="get_delivery_audit", response_model=DeliveryAudit)
def delivery_audit() -> dict:
    """Count records, pending decisions and integrity failures without disclosing record contents."""
    return call("delivery_audit")


@router.get("/delivery/audit/openapi.json", include_in_schema=False)
def audit_openapi() -> dict:
    """Generate a two-operation allowlist without disclosing the full write API."""
    return audit_app.openapi()


@router.get("/experiments")
def experiments() -> list:
    return call("experiments")


@router.post("/experiments/batch", status_code=202)
def batch(body: list[c.ExperimentRequest]) -> list:
    """Enqueue up to 32 validated scientific analysis configurations."""
    return call("batch", experiments=[x.model_dump() for x in body])


@router.post("/experiments", status_code=201)
def create(body: c.ExperimentRequest) -> dict:
    """Save a draft. Invoke its run endpoint to enqueue analysis."""
    return call("create", **body.model_dump())


@router.get("/experiments/{experiment_id}")
@router.get("/jobs/{experiment_id}")
def experiment(experiment_id: ID) -> dict:
    return call("experiment", experiment_id=experiment_id)


@router.post("/experiments/{experiment_id}/run", status_code=202)
def run(experiment_id: ID) -> dict:
    return call("run", experiment_id=experiment_id)


@router.post("/experiments/{experiment_id}/duplicate")
def duplicate(experiment_id: ID) -> dict:
    return call("duplicate", experiment_id=experiment_id)


@router.post("/experiments/{experiment_id}/cancel")
def cancel(experiment_id: ID) -> dict:
    return call("cancel", experiment_id=experiment_id)


@router.post("/experiments/{experiment_id}/archive")
def archive(experiment_id: ID) -> dict:
    return call("archive", experiment_id=experiment_id)


@router.post("/experiments/{experiment_id}/rename")
def rename(experiment_id: ID, body: c.RenameRequest) -> dict:
    return call("rename", experiment_id=experiment_id, name=body.name)


@router.delete("/experiments/{experiment_id}")
def delete(experiment_id: ID) -> dict:
    return call("delete", experiment_id=experiment_id)


@router.get("/jobs/{experiment_id}/events", response_class=StreamingResponse)
async def events(
    req: Request, experiment_id: ID, since: Annotated[int, Query(ge=0)] = 0
) -> StreamingResponse:
    """Replay persisted events then tail live events. Stop on done. Supports Last-Event-ID."""
    await run_in_threadpool(experiment, experiment_id)
    header = req.headers.get("last-event-id", "")
    if re.fullmatch("[0-9]{1,18}", header):
        since = max(since, int(header))

    async def stream() -> AsyncIterator[str]:
        cursor = since
        while not await req.is_disconnected():
            status = (await run_in_threadpool(experiment, experiment_id))["status"]
            for item in await run_in_threadpool(
                call, "events", experiment_id=experiment_id, since=cursor
            ):
                cursor = item["seq"]
                yield f"id: {cursor}\ndata: {dump(item)}\n\n"
            if status in ("completed", "cancelled", "failed", "draft"):
                yield "event: done\ndata: " + dump({"status": status}) + "\n\n"
                break
            await asyncio.sleep(0.3)

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )


@router.get("/settings")
def settings() -> dict:
    return call("settings")


@router.post("/settings")
def save_settings(body: c.SettingsRequest) -> dict:
    return call("save_settings", **body.model_dump())


@router.get("/reports/{experiment_id}", response_class=Response)
def report(experiment_id: ID, format: Literal["csv", "json", "pdf", "html", "md"] = "pdf") -> Response:
    """Download a deterministic report for a completed experiment."""
    return Response(
        exports.render(experiment(experiment_id), format),
        media_type=exports.MIME[format],
        headers={
            "Content-Disposition": f'attachment; filename="myobench-{experiment_id}.{format}"',
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
        },
    )


@router.post("/reports/generate", response_class=Response)
def generate(body: c.ExportRequest) -> Response:
    return report(body.experiment_id, body.format)


@router.post("/reports/compose", response_class=Response)
def compose(body: c.Composition) -> Response:
    """Bind separate completed analyses into one printable report."""
    items = [experiment(uid) for uid in body.experiment_ids]
    data = exports.compose(items, body)
    return Response(
        data,
        media_type=exports.MIME[body.format],
        headers={
            "Content-Disposition": f"attachment; filename=myobench-summary.{body.format}",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
        },
    )


audit_app.include_router(audit_router)
app.include_router(audit_router)
app.include_router(router)
try:
    from swagger_ui_bundle import swagger_ui_path

    app.mount("/_swagger", StaticFiles(directory=swagger_ui_path), name="swagger")

    @app.get("/docs", include_in_schema=False)
    def docs() -> HTMLResponse:
        return get_swagger_ui_html(
            openapi_url="/openapi.json",
            title="MyoBench • API",
            swagger_js_url="/_swagger/swagger-ui-bundle.js",
            swagger_css_url="/_swagger/swagger-ui.css",
            swagger_favicon_url="data:,",
            swagger_ui_parameters={"validatorUrl": None},
        )
except ImportError:

    @app.get("/docs", include_in_schema=False)
    def schema() -> dict:
        return app.openapi()


if (ROOT / "web/out").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "web/out", html=True), name="web")
