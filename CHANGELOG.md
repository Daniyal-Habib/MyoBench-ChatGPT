# Changelog

## 0.3.0

- Added 11 clinical and natural-history extracts with 19 summaries for CAPN3, DYSF, SGCG, ANO5, SGCA, SGCD and COL6A1/2/3. The [source ledger](benchmarks/sources.md) and [verification script](scripts/verify_clinical.py) cover six PMC articles. Endpoint denominators and SDs stay missing when unspecified. Selected phenotype counts retain one shared total per series.
- Added a downloadable geometry CSV, prefilled import mapping and automatic distribution charts. Divided the global stylesheet into 14 ordered sections.
- Added a retrospective agreement check for already published model output, with paired residuals, fold errors, leave-one-out sensitivity and exportable experiments.
- Added editable column roles and import presets, validation with row numbers, missing percentages by column, and CSV and JSON quality downloads. Mapped summaries and repeated visits have limits on inference.
- Added automatic device selection for the optional software profiler. It prefers CUDA, then MPS, then CPU. Settings shows the detected device and any fallback reason. Scientific calculations remain on CPU.
- Split the web workspaces into smaller components. Added mobile coverage for import correction, downloads, compute status and platform-specific backup instructions.
- Added a shared Python launcher with Bash and PowerShell entry points, a Docker Compose configuration, and CI jobs for native platforms and the container. See [local validation and platform limits](TEST_RESULTS.md) for what ran here.
- Preserved the ten prior report inputs and default output hashes, existing v1 API operations and all 19 read-only MCP tool signatures. Added CLI quality exports and clinical reliability details, and refreshed [OpenAPI](docs/openapi.json) and the [import schema](data/schemas/ImportRequest.json).

## 0.2.0

- Added three continuous clinical extracts with 47 source-linked summaries in the study, comparison, uncertainty and export workflows.
- Added a citation-only LNPDB loader, pinned snapshot, publication sensitivity analysis and annual coverage frontier.
- Added a transcript audit table for 13 published annotations, including coordinate and duplicate checks.
- Preserved existing count report hashes and isolated clinical summaries from binomial calculations. Added a read-only MCP coverage tool and CLI command.

## 0.1.0

Initial local research workbench.

- Added a curated muscular dystrophy registry, transcript accounting and a source ledger for seven retrospective publication extracts.
- Added immutable dataset import, descriptive and inferential statistics, benchmark checks, reporting-quality frontiers and an optional CPU/MPS software profiler.
- Added a local web application, REST, CLI, read-only MCP, persistent experiment history, portable backups and five export formats.

See [validation results](TEST_RESULTS.md) and [scientific scope](SCIENTIFIC_METHODS.md) before interpreting results. Code and source-data licensing are separate.
