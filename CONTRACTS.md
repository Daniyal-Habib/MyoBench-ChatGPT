# MyoBench v1 shared implementation contracts

All clients use the same synchronous Python boundary, `myobench.service.call(action: str, **params) -> dict | list`. The lead dispatches the dataset and analysis actions unchanged to `myobench.datasets.call` and `myobench.analysis.call`. Keyword names below are exact. POST bodies use [Pydantic definitions](myobench/contracts.py) via model_dump. HTTP routes below are relative to /api/v1. Return plain JSON without a wrapper. Missing means null. Raise ValueError for invalid scientific input. Adapters return 4xx with detail and request ID. No arbitrary code, URL fetching or SQL.

## Registry, studies and reproduction • lead
- GET /health for readiness. GET /genes → genes → Gene[]. GET /genes/{symbol} → gene(symbol) → Gene. Base Gene fields symbol, subtype, protein, phenotype, function, reference, identifier plus flat reference fields and transcripts[]. /genes/{symbol}/references derives from the same record.
- GET /studies → studies → (Report | ClinicalReport)[]. GET /studies/{id} → study(report_id) → Report | ClinicalReport. See schema.py and benchmarks/reports.json. Additional source_meta holds bibliographic metadata.
- POST /benchmarks/reproduce → reproduce(ReproduceRequest fields) → {id,source:Report,rows,summary,method,level,unit,warnings:string[],model}. Rows include label,n,events,reported,reproduced,ci:[lower,upper]|null,delta,match,missing. Percent scale. Summary keys in evaluation.py. Example body {"report_id":"sgcb-r4","method":"wilson","level":0.95}.
- POST /benchmarks/compare → compare(CompareRequest fields) → {reports:[reproductions],checks:[{left,right,blocked_by:string[],tests,interpretation}]}.
- POST /benchmarks/pareto → pareto(ParetoRequest fields) → {cards:[{id,...summary}],frontier:string[],excluded:string[],dominated_by:{id:string[]}}.

## Dataset actions • engineer 2
- GET /datasets → datasets → Dataset[] includes curated reports by ID, linked through catalog.catalog(), plus catalog.measurements (dict keyed by length-sgcb etc, values list of component rows). GET /datasets/{id} → dataset(dataset_id) → Dataset. Dataset fields {id,name,category,version,source,license,columns:string[],numeric_columns:string[],units:Record<string,string>,row_count,sha256,metadata,created}. Additional fields permitted.
- GET /datasets/{id}/rows → rows(dataset_id,offset=0,limit=50,search="",sort="",desc=False) → {columns:string[],rows:object[],total:number}. GET /datasets/{id}/versions → versions(dataset_id) → Dataset[]. GET /datasets/{id}/quality → quality(dataset_id) → {row_count,column_count,missing,duplicates,completeness:0..1,columns:Record<string,object>,warnings:string[]}. GET /datasets/{id}/export renders rows through adapter.
- POST /datasets/preview multipart file → preview(filename:str,data:bytes) → {token,columns:string[],rows:object[],types:Record<string,string>,quality,format,encoding}. POST /datasets/import → import(ImportRequest fields) → Dataset. Map original column to final name. Units/types keyed by final name. Keep original bytes immutable.

## Scientific actions • engineer 2
- POST /statistics/{summary,confidence,correlation,test} → same action name with StatsRequest fields. All include {dataset_id,method,warnings:string[],assumptions:string[]}. summary → {columns:{[column]:{count,missing,mean,median,std,min,max,q1,q3,histogram:[{lower,upper,count}],...}}}. confidence → {intervals:[{column,n,estimate,lower,upper,level,method}]}. correlation → {pairs:[{x,y,n,r,p}]}. test → {statistic,p,effect}. Additional values permitted. Methods auto defaults per endpoint, confidence t/normal/bootstrap/wilson, correlation pearson/spearman/kendall, test student/welch/paired/mannwhitney/wilcoxon/anova/kruskal/chi2/fisher/shapiro/levene/ks. Explicit independent flag for independent sampling. Example {"dataset_id":"sgcb-r4","columns":["n"]}.
- POST /measurements/audit → audit(AuditRequest fields) → {dataset_id,components:[{label,value,unit,converted}],unit,reported,recalculated,difference,relative_difference,method,warnings:string[],source}. Published dataset columns label,value,unit,reported_total,total_unit. Preserve missing values. No prospective assembly.

## Experiments, jobs and settings • lead
- GET /experiments → experiments → Experiment[]. GET /experiments/{id} or /jobs/{id} → experiment(experiment_id) → Experiment. Fields {id,name,kind,params,project,description,created,updated,status,elapsed,result,error,archived}. Status draft/queued/running/completed/failed/cancelled. Seconds elapsed. Result is action output.
- POST /experiments → create(ExperimentRequest fields) → draft Experiment. Example {"name":"SGCB check","kind":"reproduce","params":{"report_id":"sgcb-r4"}}. POST /experiments/{id}/{run,duplicate,rename,archive,cancel} → same action(experiment_id, plus name for rename) → Experiment. Run enqueues. DELETE /experiments/{id} → delete(experiment_id). GET /jobs/{id}/events streams SSE from events(experiment_id,since=0), array of events with seq.
- GET /settings → settings → SettingsRequest fields plus runtime info. POST /settings → save_settings(SettingsRequest fields).
- Integration engineer owns POST /reports/generate (ExportRequest body, binary download) and GET /reports/{id}?format=pdf (experiment ID). Formats pdf/html/md/csv/json. Escape formulas and HTML.

## CLI and MCP • engineer 3
Typer commands start, doctor, genes list/show, datasets list/import/inspect/validate, stats summary/confidence, benchmarks reproduce/compare, experiments list/run and reports export. MCP stdio read-only tools list_genes, get_gene_reference, list_studies, get_study, list_datasets, inspect_dataset, get_dataset_quality, get_dataset_provenance, audit_reported_measurements, calculate_summary_statistics, calculate_confidence_intervals, calculate_correlation, reproduce_benchmark, compare_benchmark_reports, analyze_benchmark_reliability, list_experiments, get_experiment_results and get_scientific_references. Tool parameters mirror the service. No raw filesystem tools.

## Additional release endpoints

* POST /experiments/batch accepts an array of up to 32 ExperimentRequest objects. Each record gets its own status, events and result.
* POST /reports/compose accepts an ordered array experiment_ids (1–8 completed experiments), a name, format (pdf or html), and boolean flags charts, tables and software. It binds independent records into one file without pooling measurements.
* See [OpenAPI](docs/openapi.json) and [the generated schemas](data/schemas/). Regenerate with `python scripts/contracts.py` in the installed environment.

## Clinical summaries and publication coverage

- The [clinical schema](data/schemas/ClinicalReport.json) uses kind=clinical and one row per endpoint, group and visit. For these studies /benchmarks/reproduce returns reported_ci, reported_width, calculated_ci, calculated_level, missing and warnings per row. Only the explicit assume_normal flag enables exploratory t estimates for eligible means. Method applies to binomial reports only. Cross-study tests and pooling are withheld for clinical summaries.
- For /benchmarks/pareto send {"report_ids":["lnpdb-coverage"],"dimensions":["publications","largest_share"]}. Annual cards contain publications, records, largest_share and remaining_min/max. This path shares the experiment runner and is also available as the read-only MCP tool publication_coverage and the CLI command benchmarks coverage.
- Versioned built-in tables include transcript-audit and lnpdb-coverage. The standalone `scripts/verify_public.py` tool can request the pinned LNPDB file. The separate `scripts/verify_clinical.py` checks six pinned PMC XML snapshots on explicit request. No API action accepts an arbitrary network location.

## Additive interfaces in 0.3.0

The v1 prefix and all older operations are retained. Use [the import schema](data/schemas/ImportRequest.json) for exact input constraints. Source keys in `mapping` identify original columns. `units`, `types` and the values of `roles` refer to final names. Presets are editable starting points for UI suggestions. Omitting `roles` sends no assignments. The counts preset validates a mapped metric as a nonnegative integer and checks it against the mapped denominator when both are present. A partial example follows.

```json
{
  "mapping": {"value": "estimate"},
  "types": {"estimate": "number", "scale": "text"},
  "preset": "estimate_ci",
  "roles": {"metric":"estimate","lower":"lo","upper":"hi","denominator":"n","group":"arm","year":"year","unit":"scale"}
}
```

|Interface|Behavior|
|---|---|
|GET `/examples/grid-counts.csv`|Download a non-biological demo CSV. Use the regular preview and import calls. The exact file is identified as Software demo.|
|POST `/statistics/model-audit`|Use [ModelAuditRequest](data/schemas/ModelAuditRequest.json) with two positive numeric columns in a single common unit. Research tables require the Model evaluation category and explicit confirmation. Returns matched pairs, MAE, RMSE, AFE, AAFE, within-twofold count, omission sensitivity, provenance and warnings. Save using experiment kind `model_audit`.|
|POST `/benchmarks/reproduce`|Clinical rows now allow serum CK in IU/L and descriptive phenotype counts with statistic `count` and unit `cases`. A series total is shared across categories. The normality flag is invalid for those counts.|
|GET `/datasets/{dataset_id}/quality`|Includes source, version, hashes, role assignments, warnings, duplicate count, missing cells, and per-column `missing_percent` on a 0–100 scale. Completeness remains a fraction.|
|GET `/datasets/{dataset_id}/quality/export?format=csv`|Downloads one row per column. Use `format=json` for the complete quality response including warnings.|
|GET or POST `/settings`|The response adds `compute` with the automatic profiler device, CUDA/MPS and PyTorch availability and an optional fallback reason. These are detected at runtime and excluded from settings writes.|
|CLI|Use `datasets import --roles` with a JSON map, `--preset`, `--types` and `--units`. Use `datasets quality ID --format csv --output quality.csv` and `benchmarks reliability ID` for read-only inspections.|
|Read-only MCP|The existing `get_dataset_quality` and `analyze_benchmark_reliability` tools expose quality fields and clinical endpoint details respectively. The 19 tool names and parameter schemas remain unchanged.|
