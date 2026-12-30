# MyoBench architecture

Local retrospective review only. The five engineering roles refer to development. The installed product runs deterministic functions with no AI runtime. The [interface contract](CONTRACTS.md), [Pydantic bodies](myobench/contracts.py), [evidence models](myobench/schema.py) and generated OpenAPI define the integration boundary.

## Layout and ownership

See the [full repository tree](docs/TREE.md), [HTTP schema](docs/openapi.json) and [data contracts](data/schemas). The workbench is a single installable Python library, a static web client and first-party adapters.

The release separates platform support, evidence and import validation, the web client, and QA. These responsibilities belong to contributors. Offline execution uses ordinary typed Python functions. Importing a numerical module never starts an HTTP server.

### Platform and client boundaries in 0.3.0

- [The launcher](scripts/run.py) owns setup, static compilation, readiness checks, and shutdown. The Unix and PowerShell wrappers locate a bootstrap interpreter. A process lock serializes migrations across CLI, web and MCP with flock on Unix and byte-range locking on Windows.
- [Docker Compose](docker-compose.yml) publishes the container only on host loopback. The final image runs as an unprivileged user. SQLite, previews, and immutable blobs live under the mounted `/data` volume.
- The web [page](web/app/page.tsx) composes typed [components](web/app/components). Shared state, queries and controls live in [lib](web/app/lib.tsx). Role suggestions live in [datasetMapping](web/app/datasetMapping.ts). The server validates explicit roles using the final names after renaming.
- [Global CSS](web/app/globals.css) imports [14 ordered stylesheets](web/app/styles). Theme variables load first and responsive rules last. The [demo CSV](examples/grid-counts.csv) enters through the same preview and validation steps as a local file. The [paired audit](myobench/model_audit.py) shares experiment persistence and export with other statistics.
- [Device detection](myobench/performance.py) runs in a cached subprocess for the optional digits profiler. General statistics and published calculations run on CPU independently of the probe. Device measurements belong to separate software records.

## System and computational flow

```mermaid
flowchart LR
 React -->|loopback JSON and SSE| FastAPI
 FastAPI --> Service
 Typer --> Service
 MCP[Read-only MCP stdio] --> Service
 Service --> Catalog
 Service --> Analysis
 Service --> Jobs
 Jobs --> Analysis
 Jobs --> SQLite
 Analysis --> DuckDB --> Parquet
 Catalog --> Snapshots
 SQLite --> Reports
```

```mermaid
flowchart TD
 File --> Limit[Verify format and size]
 Limit --> Preview[Inspect encoding, types, missingness and duplicates]
 Preview --> Map[Map columns, units and provenance]
 Map --> Validate
 Validate -->|rejected| Preview
 Validate -->|confirmed| Immutable[Hash original and create versioned Parquet]
 Immutable --> Input[Resolve version, source and units]
 Input --> Check{Adequate data and assumptions?}
 Check -->|no| Warning[Withhold unsupported measurements]
 Check -->|yes| Compute[Float64 calculation, explicit seed where needed]
 Compute --> Audit[Check intervals, discrepancy and compatibility]
 Audit --> Record[Save config, output, provenance, warnings and hashes]
 Warning --> Record
 Record --> Export
```

## Logical schema and storage

```mermaid
erDiagram
 GENE ||--o{ STUDY : indexed_by
 STUDY }o--o{ EXPERIMENT : frozen_references
 DATASET_VERSION }o--o{ EXPERIMENT : frozen_inputs
 EXPERIMENT ||--o{ EVENT : records
 EXPERIMENT |o--o{ EXPERIMENT : duplicated_as
```

The [Alembic migration](migrations/versions) maintains experiments.sqlite3. SQLite stores structured fields as JSON text and times as UTC ISO 8601. The [dataset loader](myobench/datasets.py) initializes datasets.sqlite3 separately. Experiment inputs freeze IDs, versions and hashes, including links across these stores. The diagram shows logical links. Foreign keys enforce study-to-gene and event-to-experiment relationships.

|Table|Key and stored fields|
|---|---|
|genes|symbol primary key, sha256, source. The checked snapshot holds the full metadata and transcripts.|
|studies|id primary key, gene, version, sha256, source. The reviewed JSON holds the measurements.|
|dataset_versions|id primary key, family and version unique together, metadata and quality JSON. Original and analytical files are stored under their hashes.|
|experiments|id primary key, optional parent, name, kind, description, project, params, inputs, environment, created, updated, status, archived, result, error, elapsed, owner process ID, output_hash|
|events|seq autoincrement primary key, experiment_id, time, phase, data. The sequence index supports replay by experiment and ordinal.|
|settings|key primary key, value|
|profiles|id primary key, data for a software performance run|

Events persist status changes for replay through SSE. On restart, jobs owned by vanished processes become failed with an interruption event. A rerun creates a linked record. There is no in-memory job state required to reopen a completed result.

Use parameterized queries, short transactions, stable UTC timestamps, bounded workers and checksummed immutable versions. Keep personal data out of scientific examples and request logs. Store application data below MYOBENCH_HOME. Treat reported values and calculated estimates separately. Default to no pooling when cohorts, units, endpoints or observation periods differ. Only reporting and software measures may be Pareto objectives.

## Dependency plan

Python 3.11–3.13, uv lock and npm lock. The machine-readable [Python manifest](pyproject.toml) and [web manifest](web/package.json) specify exact direct versions. Use uv.lock and web/package-lock.json for transitive resolution. Python packages include Pydantic, SQLAlchemy, Alembic, DuckDB, Polars, PyArrow, NumPy, SciPy, pandas, statsmodels, scikit-learn, Pint, OpenPyXL, FastAPI, Uvicorn, Typer, Rich, HTTPX, MCP and ReportLab. Optional Torch runs the non-biological profiler only. Use Next, React, TypeScript, Tailwind, Lucide and Recharts with local assets. Test with pytest, Ruff, mypy, UI unit tests and Playwright.

## Acceptance strategy

Test formulas against hand references and independent libraries, including zero denominators, sparse samples, constant columns and failed assumptions. Check typed requests, duplicate versions, file handling, immutable hashes, repeatability, background transitions and restart persistence. Exercise HTTP, Typer and MCP on the same records. Verify rendered exports and browser interactions in both themes. Record elapsed time and hardware for software benchmarks separately from research. Document unavailable evidence and untested platforms.

## Additional evidence types in 0.2.0

The catalog validates a union of count reports and clinical summaries and separates them before any calculation. The clinical module preserves reported means, SDs and adjusted intervals. Experiment snapshots retain the source record hash, estimator settings and audited output. Generic statistics reject mixed clinical tables. The public data module validates the separate LNPDB citation projection, then computes annual reporting coverage from immutable counts. All views and exporters use these service results. The optional standalone citation verifier has no server endpoint.
