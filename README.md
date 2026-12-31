# MyoBench 0.3.0

**A local workbench for reproducible muscular dystrophy research.** Inspect a reported number, open its source, check the arithmetic and save the calculation with its assumptions and software environment.

MyoBench works with fixed aggregate evidence and published reference annotations. It supports retrospective analysis only. It does not design treatments, rank biological candidates, make clinical recommendations or predict delivery performance. The optional MCP server gives external clients read-only tools. The workbench runs without an account, AI model, cloud service or API key.

[Download v0.3.0](https://github.com/Daniyal-Habib/MyoBench-ChatGPT/releases/tag/v0.3.0) · [Try the example CSV](examples/grid-counts.csv) · [Browse sources](benchmarks/sources.md) · [Read the methods](SCIENTIFIC_METHODS.md)

| [Workbench overview](docs/overview.png) | [Natural history](docs/natural-history.png) |
|---|---|
| ![SGCB event rates and the study library](docs/overview.png) | ![Two visits in the same dysferlinopathy cohort](docs/natural-history.png) |

## Quickstart

Run one command from the repository root. Native installations need Node.js 22 or newer with npm, plus either Python 3.11–3.13 with venv or uv. Installation uses the checked-in lockfiles. The first run and some upgrades need network access to install packages. When uv is missing, the helper installs it under `.tools`. Allow several GB for dependencies and build caches.

|Platform|Start|Stop from another terminal|
|---|---|---|
|macOS| `./run.sh` | `./run.sh stop` |
|Linux with Bash| `./run.sh` | `./run.sh stop` |
|Windows PowerShell| `.\run.ps1` | `.\run.ps1 stop` |
|Any supported Python| `python scripts/run.py` | `python scripts/run.py stop` |
|Docker Desktop or Engine with Compose v2| `docker compose up --build` | `docker compose down` |

Open **[the workbench](http://127.0.0.1:8000/)** or [interactive API documentation](http://127.0.0.1:8000/docs). The native launcher prepares the environment, migrates SQLite, checks reference files, builds the static client and checks both HTTP surfaces before opening a browser. Control-C stops the foreground server. If port 8000 is busy, set `MYOBENCH_PORT` in both native terminals. On Linux, install the distribution's Python venv package if needed. If PowerShell script execution is restricted, use `py -3 scripts/run.py`.

**First run** — Choose **Import dataset → Try sample dataset** to preview [12 rows of geometry data](examples/README.md). Review or edit the suggested roles, then choose **Import sample & view charts**. The histogram opens automatically. No clinical measurements are involved.

### Native setup and offline use

Append `doctor`, `setup`, `build`, `test`, `dev` or `stop` to any native launcher. `dev` starts the same static app without opening a browser. With the current release installed, use these commands to test offline operation and activate the environment for the CLI examples.

**macOS and Linux**

```sh
UV_OFFLINE=1 npm_config_offline=true ./run.sh dev
# In another terminal at the repository root
source .venv/bin/activate
myobench doctor
```

**Windows PowerShell**

```powershell
$env:UV_OFFLINE = "1"
$env:npm_config_offline = "true"
.\run.ps1 dev
# In another PowerShell window at the repository root
.\.venv\Scripts\Activate.ps1
myobench doctor
```

If activation is unavailable, invoke `.\.venv\Scripts\myobench.exe` directly. An upgrade that needs a missing build dependency requires setup with network access before offline operation. Publication links and the optional source verification downloads require a network connection. Local analyses, search, exports and MCP work offline.

### Docker

The [Compose file](docker-compose.yml) publishes only `127.0.0.1:8000`. The image runs as a non-root user with `MYOBENCH_HOME=/data` on the persistent `myobench-data` volume. Native and Docker workspaces are separate. Use `docker compose up --no-build` to reuse a built image and `docker compose exec myobench myobench doctor` to inspect it. The default image uses CPU. Ordinary `docker compose down` retains data. Adding `-v` deletes the volume.

See [verification results](TEST_RESULTS.md) for the hosts and devices actually tested.

## Reproduce a published result

1. In **Gene Explorer**, open SGCB. Choose an Ensembl transcript and inspect its accession, length and reference. Protein information belongs to the canonical UniProt entry. A dash marks unavailable information.
2. In **Measurement Auditor**, choose the SGCB primary transcript. Select a bar segment to inspect a component. The auditor sums inclusive exon spans and compares the result with the annotated length. Type `knt` to view kilonucleotides. The auditor keeps nt, bp and aa distinct.
3. Under **Benchmarks**, choose LGMD R4, phase 1/2. The source is [Mendell et al., Table 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC10803256/). The first row reports 5 of 6 participants. The calculated 83.333…% agrees with the printed 83.3% at the publication's precision. Select a row or focus an interval and press Enter to see its inputs. The wide calculated interval reflects limited sample size.
4. Change the interval method from Wilson to exact. Under **Uncertainty**, inspect measurement availability and the alternate interval calculation. Published limits are only checked when both bounds, the method and level agree with the request.
5. Choose **Save experiment** and **Save & run**. Open the result in **Experiments** to inspect its events, source versions, output hash and warnings. Rerunning creates a linked record. Archive, restore, duplicate, rename, cancel or delete from this view.
6. In **Comparisons**, examine studies side by side. Method, cohort, time, normalization, independence and other checks can block statistical comparison. In **Pareto Analysis**, choose reporting dimensions and direction. Dominance refers to reporting or computational measurements only. There is no combined quality score.

![MyoBench measurement auditor with a real annotated transcript](docs/audit.png)

### Evidence inventory

The default catalog contains 13 gene records, 13 transcript accounting tables, one protein property table and 21 extracts from 14 publications, plus an annotation audit and citation coverage table. DMPK adds related-disease context to the 12 requested genes. AAV extracts cover SGCB and DMD. The AOC study concerns myotonic dystrophy type 1 and includes placebo participants. The LNP extract describes sample sizes in a DMD mouse study. It cannot establish an event rate. None of these source extracts supplies disjoint, held-out model predictions. Model calculations require suitable published inputs.

The [source ledger](benchmarks/sources.md) lists original publications and rights. Source review applies to these selected rows at the recorded retrieval date. Recheck subsequent corrections yourself. The [methods guide](SCIENTIFIC_METHODS.md) explains formulas, denominators, uncertainty and the distinction between experimental observations, published predictions and mathematical results.

## Clinical outcomes

Choose **Benchmarks** or **Uncertainty** and select a clinical study. Fourteen clinical extracts include 66 summaries across cohorts, visits and case series. A single publication can have both an adverse event extract and a clinical extract.

|Study ID|Included observations|Interpretation|
|---|---|---|
|[sgcb-outcomes](https://doi.org/10.1038/s41591-023-02730-9)|38 SGCB, creatine kinase (CK), NSAD and timed function summaries|Means and SDs by cohort and visit. Cohort 2 has fewer participants at later visits.|
|[fortify](https://pubmed.ncbi.nlm.nih.gov/43164410/)|7 FKRP trial contrasts including CK, NSAD and walking velocity|Adjusted differences with published 95% or 99% limits. Endpoint sample sizes are unavailable in the abstract.|
|[embark-expression](https://doi.org/10.1038/s41591-024-03304-z)|2 micro-dystrophin biopsy summaries|EMBARK in DMD. The sample consists of 17 treated and 14 placebo participants.|
|[capn3-spirometry](https://pmc.ncbi.nlm.nih.gov/articles/PMC4818744/)|CAPN3 forced vital capacity (FVC) and FEV1 at inclusion|Mean and SD as percent predicted. Endpoint denominators unavailable.|
|[dysf-fvc](https://pmc.ncbi.nlm.nih.gov/articles/PMC9311426/)|DYSF baseline and year 3 FVC|Same 162 participants at each visit. The paired change SD is unavailable.|
|[sgcg-fvc](https://pmc.ncbi.nlm.nih.gov/articles/PMC11431404/)|SGCG respiratory assessment|The FVC percentage has no printed SD.|
|[capn3-ck, dysf-ck, ano5-ck](https://pmc.ncbi.nlm.nih.gov/articles/PMC12386104/)|Three separate serum CK summaries in U/L from one study|No CK-specific denominator. Results stay separate by genotype.|
|[sgca-ck, sgcd-ck](https://pmc.ncbi.nlm.nih.gov/articles/PMC13255415/)|Two pediatric CK means in IU/L from Table 1|The study reports ranges. Neither an endpoint-specific sample size nor an SD is available.|
|[col6a1-phenotypes, col6a2-phenotypes, col6a3-phenotypes](https://pmc.ncbi.nlm.nih.gov/articles/PMC4520221/)|Nine phenotype counts from Table 6|Each gene has a separate series total. The selected categories cover only part of that series. No prevalence estimate is calculated.|

The [source ledger](benchmarks/sources.md) records reuse terms, table locations and exclusions. To check the 19 observations added in this release, run `python scripts/verify_clinical.py --download`. The verifier checks six pinned XML digests, article identifiers, license declarations where applicable, values and denominators. For offline verification, use `--directory PATH` with the six XML files named by numeric PMC ID, for example `9311426.xml`. Use `python scripts/checksums.py` to verify the bundled evidence files locally.

Choose an endpoint, then select a dot or table cell for the source location and original units. The chart and the table show the selected endpoint. Saving the experiment retains the entire extract. An SD measures spread. Only enable exploratory mean intervals when the stated assumptions are defensible. The engine never applies an event-rate formula to expression, changes, timed tests or adjusted differences.

![SGCB NSAD values with actual follow-up denominators](docs/clinical.png)

Clinical extracts follow [ClinicalReport](data/schemas/ClinicalReport.json). They are curated snapshots. The reviewed CLI importer continues to accept count-based reports. The general import screen supports flat tables.

## Check reference lengths

In **Measurement Auditor**, expand **Compare published transcript lengths**. Select a gene for exon-level details or export all 13 checks to CSV. The source annotations include untranslated regions. The audit checks existing accessions, coordinates, non-overlap and totals. It provides no promoter or vector configuration recommendations.

## Public citation coverage

Choose **LNPDB coverage** from Overview or select **LNPDB · Publication coverage** under **Uncertainty** or **Pareto Analysis**. In **Datasets**, open the same table and choose **Analyze** for a distribution of row counts per PMID. Annual points compare the breadth of published coverage with its concentration in one paper. Click a row to inspect the data behind the result.

![Coverage and leave-one-paper-out sensitivity by publication year](docs/public.png)

The offline table is a bibliographic projection of [LNPDB](https://doi.org/10.1038/s41467-026-68818-1). It covers 19,528 records grouped by 42 PMID values. Only 41 IDs matched publication years in the frozen lookup. The loader counts citations and discards all other source fields. No formulation data, performance data or RDKit descriptors are distributed. The collection is general LNP literature and cannot establish LGMD-specific observations.

After activating the environment, run any of these commands from the checkout.

```sh
myobench --json benchmarks reproduce sgcb-outcomes
myobench --json benchmarks reproduce fortify
myobench --json benchmarks coverage --objective records
myobench stats summary lnpdb-coverage records
myobench datasets inspect transcript-audit
python scripts/verify_public.py --download
```

The final command explicitly downloads the pinned CSV into memory, verifies size and SHA-256, recomputes the PMID counts and compares them with the bundled snapshot. Use `--csv /path/to/LNPDB.csv` for an existing copy. Year metadata stays frozen. The verification script accepts only the reviewed file and does not change the workspace. Routine application use remains offline.

## Bring a table

Use **Import dataset** to select or drop CSV, TSV, JSON, JSONL, XLSX or Parquet. Use a flat table with headers or JSON object keys. The first ten rows, inferred types and quality checks appear before import. Specify the column mapping, types, units, source, reuse terms, version and context. Confirm only after review. Set **Previous version** for a new version of a dataset. Original bytes and a Parquet representation are separately hashed. Previous versions remain accessible.

* Try the [CSV](data/examples/sgcb-measurements.csv) or [JSON](data/examples/sgcb-measurements.json) example using the [import notes](data/examples/README.md). The auditor expects label, value, unit, reported_total and total_unit, with a single total per table.
* **Data Quality** shows missingness, duplicate counts, numerical ranges, conflicts and outlier flags. Import does not silently discard flagged rows. Map numeric identifiers to text.
* **Molecular Properties** accepts the molecular category and arbitrary published numeric descriptors. Use the built-in canonical protein table to inspect distributions and pairwise correlations. Scatter previews use the first 500 rows. Summary calculations use the selected version's full table.
* **Statistical Analysis** offers descriptive summaries, intervals, correlations and tests. In a summary, switch among histogram, box plot, empirical CDF, Q–Q, density and violin views. Choose a missingness policy. Confirm independence only when study design warrants it. For published counts, select Wilson with events and n in that order. The result is a fraction in this tool and a percentage on benchmark screens. For paired data each row must be an aligned pair.
* **Reports** combines up to eight completed records into a PDF or HTML document with selectable detail, rate bars and software appendix. Analyses remain separate. **Exports** offers one saved analysis as PDF, HTML, Markdown, JSON or CSV. Use JSON for full precision and machine reuse. Flattened CSV uses JSON Pointer paths. Each chart's download menu offers SVG and PNG.

General table imports record user-supplied provenance. They cannot authenticate a source or validate rights. Use the separate reviewed benchmark path below to add a study to the benchmark catalog.

### Check a published model against measurements

This workflow supports retrospective review of a published pharmacokinetic or PBPK validation table. The built-in studies do not supply such pairs. Try the geometry demo to check the arithmetic.

1. Import a table containing one matched positive observation and one already published prediction per row. Use **Model evaluation** as the category. Record the source, rights and version. Keep each study, model, cohort and endpoint in a separate file.
2. Set both columns to **number** and enter the same unit for each. Verify the row alignment, common scale and source table.
3. Choose **Analyze → Compare observed and predicted**. Select both columns, specify the endpoint and source locator, confirm the match and choose **Calculate agreement**.
4. Inspect residuals, absolute and squared errors, fold errors and sensitivity to omitting one pair. Save the experiment to keep the input hashes, parameters, environment and results.

The same [agreement check](data/schemas/ModelAuditRequest.json) runs through `POST /api/v1/statistics/model-audit` or the CLI. With the bundled demo imported, replace `ID` with its dataset ID.

```sh
myobench --json stats model-audit ID observed predicted --unit cells --endpoint "Grid count" --locator "examples/grid-counts.csv"
```

For research tables, supply the actual endpoint, names, unit and locator and add `--confirmed` after checking the pairs. [The methods guide](SCIENTIFIC_METHODS.md#agreement-of-fixed-aggregate-pairs) explains the limitations. The app does not simulate drug distribution, fit a model or generate predictions.

### Map columns and export a quality report

Choose **Estimate and confidence interval**, **Counts and denominators**, **Longitudinal observations** or **Custom**. Review every suggested role. The app follows renames and leaves unassigned roles empty. Each role uses a separate column. A mapped count must be a whole number between zero and its denominator. Years and denominators require positive whole numbers. Bounds must be ordered and use the same unit as the metric. Validation identifies the first affected data rows, including errors beyond the preview.

Open **Datasets** or **Data Quality** and choose **CSV** for a row per column or **JSON** for the full diagnostic record. Missing percentages use all rows. Blank measurements remain missing. Downloading quality diagnostics excludes the original observation rows. Source and license information still appear in the export.

For a local count table with headers `events`, `total` and `cohort`, this shell example uses the source and reuse terms you have reviewed.

```sh
myobench datasets import "$FILE" --source "$SOURCE_URL" --license "$RIGHTS" \
  --mapping '{"total":"n"}' --preset counts \
  --roles '{"metric":"events","denominator":"n","group":"cohort"}'
myobench datasets quality ID --format csv --output quality.csv
myobench --json datasets quality ID
```

Replace `ID` with the returned dataset ID. In the API, use `GET /api/v1/datasets/{dataset_id}/quality/export?format=json`. See [the shared contracts](CONTRACTS.md) for supported options. Mapped aggregate summaries and repeated visits are ineligible for cross-row inference. The counts preset allows a separate Wilson interval on each complete event and denominator pair.

## Python and CLI

After activating the environment, these commands run against the same workspace as the browser.

```sh
myobench doctor
myobench genes list
myobench --json genes show SGCB
myobench datasets list
myobench datasets inspect length-sgcb
myobench datasets validate sgcb-r4
myobench stats audit length-sgcb --unit knt
myobench stats summary protein-properties mass_da
myobench stats confidence sgcb-r4 events n --method wilson
myobench benchmarks reproduce sgcb-r4 --method exact --level 0.95
myobench benchmarks compare sgcb-r4 embark
myobench --json benchmarks reliability dysf-fvc
myobench experiments create "Review SGCB" reproduce '{"report_id":"sgcb-r4"}'
myobench experiments list
```

Use the returned ID in `myobench experiments run ID`, then `myobench reports export ID --format pdf --output review.pdf`. The export command avoids overwriting files. `myobench experiments import review.json` restores a JSON configuration as a new draft, requiring the referenced datasets. Use `myobench --help` for shell completion and other options.

```sh
myobench datasets import data/examples/sgcb-measurements.csv \
  --source 'https://rest.ensembl.org/lookup/id/ENST00000381431?content-type=application/json;expand=1' \
  --license 'Ensembl terms' --category Measurements \
  --units '{"value":"nt","reported_total":"nt"}'
```

For an additional **reviewed aggregate benchmark** use a single JSON object matching [Report](data/schemas/Report.json). See [the first seven count-based objects](benchmarks/reports.json). CSV and Parquet with repeated metadata or local SQLite and DuckDB files with an aggregates table are also accepted by this CLI path. Review original units, counts, assumptions, source locator, publication identity, sample overlap, precision and reuse rights. Then run

```sh
myobench benchmarks import "$FILE" --source "$SOURCE_URL" \
  --license "$RIGHTS" --reviewer "$REVIEWER" --attest
```

The shell variables stand for the reviewed file and its actual metadata. The source and rights fields must exactly match the record. Supply a unique ID and version. Source metadata can carry species, design, population_id, trial_id, normalization and evaluation_set. Only use prediction for a published constant probability in a disjoint group and predicted_class for an original published decision. Include the holdout and independent flags only when verified. Publication metric checks require the same definitions, units and weighting.

Use Python without launching HTTP, MCP or the UI

```python
from myobench.service import call
from myobench.statistics import interval

study = call("reproduce", report_id="sgcb-r4")
print(study["rows"][0], study["warnings"])
print(interval(5, 6, .95, "wilson"))
print(call("audit", dataset_id="length-sgcb")["difference"])
print(call("compare", report_ids=["sgcb-r4", "marina"])["checks"])
print(call("pareto", report_ids=["sgcb-r4", "marina", "kenjo"],
           dimensions=["completeness", "uncertainty_coverage"]))
```

## Delivery record audit

Open **Settings → Workspace audit** or run `myobench --json delivery audit`
to check aggregate counts, pending records, review receipts, legacy reviews
and integrity failures in a local workspace. Migration 0003 protects stored
snapshots and marks older decisions that lack review receipts.

The default MCP server retains the original 19 retrospective tools.
`myobench mcp --audit-only` shares only the privacy brief and aggregate
counts. Both MCP profiles are read-only. Neither grants scientist approval
or clinical or laboratory authorization. Provider policies still apply.
See the [connection guide](docs/AI_INTEGRATION.md) for the restricted
loopback service and OpenAPI schema.

## Local API and MCP

Use [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) or the [checked-in API schema](docs/openapi.json). All API routes begin with /api/v1.

```sh
base=http://127.0.0.1:8000/api/v1
curl -fsS "$base/genes/SGCB"
curl -fsS "$base/benchmarks/reproduce" -H 'Content-Type: application/json' \
  -d '{"report_id":"sgcb-r4","method":"wilson","level":0.95}'
curl -fsS "$base/experiments" -H 'Content-Type: application/json' \
  -d '{"name":"Reference audit","kind":"audit","params":{"dataset_id":"length-sgcb"}}'
```

POST an empty object to /experiments/{id}/run to enqueue a draft. The response carries the job ID. Watch /jobs/{id}/events with SSE or poll /jobs/{id}. The batch endpoint /experiments/batch accepts up to 32 experiment definitions. Download /reports/{id}?format=pdf after completion. See [contracts](CONTRACTS.md) for the shared action names.

For optional MCP, use a client supporting local stdio processes. Replace the absolute example path with the installed checkout.

```json
{
  "mcpServers": {
    "myobench": {
      "command": "/absolute/path/to/MyoBench/.venv/bin/myobench",
      "args": ["mcp"]
    }
  }
}
```

On Windows use the full path to `.venv\Scripts\myobench.exe` with escaped backslashes in JSON. Use `get_dataset_quality(dataset_id)` to inspect roles and omissions and `analyze_benchmark_reliability(report_id)` to inspect the source hash and any clinical endpoint summaries.

The [19 MCP tools](myobench/mcp_server.py) read existing data and run bounded computations. They cannot run arbitrary code, issue SQL, import local paths or change experiments. An external client can see the information it requests. Consider that client's data policy before connecting it. Use a separate MYOBENCH_HOME for a restricted evidence collection.

## Storage, backup and privacy

MyoBench binds to loopback. It has no login or multi-user isolation. Use a trusted local account and de-identified, non-sensitive inputs. It sends no datasets to remote services. Framework telemetry is disabled in the launch scripts. The default workspace is `~/.local/share/myobench`. Set `MYOBENCH_HOME` to the same absolute directory in all clients to share another workspace.

The workspace holds experiment and dataset SQLite files, immutable originals and Parquet in blobs, reviewed studies in imports and unconfirmed previews in staging. Retain a private backup of this directory. Stop all writers first. Use fresh destination names.

```sh
python -m myobench.maintenance backup ../myobench-backup
python -m myobench.maintenance restore ../myobench-backup ../myobench-restored
MYOBENCH_HOME="$(cd ../myobench-restored && pwd)" ./run.sh
```

In PowerShell, use the same Python commands after activation, then set `$env:MYOBENCH_HOME = (Resolve-Path ..\myobench-restored).Path` and run `.\run.ps1`. **Settings → Backup and export** shows the current data directory and platform-specific commands.

For Docker, stop the service and use a temporary container with a mounted backup destination outside the workspace. In a POSIX shell, run the following from the project directory.

```sh
docker compose stop
mkdir -p ../myobench-backups
# The container user (UID 10001) must have write access to this directory.
docker compose run --rm --no-deps -v "$(cd ../myobench-backups && pwd):/backup" myobench python -m myobench.maintenance backup /backup/snapshot
```

Restore verifies checksums and refuses an existing destination. Only restore trusted backups. Unconfirmed previews and package caches are excluded. To discard staged previews, use `python -m myobench.maintenance clear-previews`. Backups contain data in clear text.

## Testing, performance and limitations

* Run `python scripts/run.py test` for Python, TypeScript and Vitest. Run `python scripts/run.py build` before browser tests. With Chrome installed use `(cd web && MYOBENCH_BROWSER=chrome npm run e2e)` and `BROWSER_CHANNEL=chrome node tests/e2e/workbench.cjs`. For Playwright Chromium install the browser locally and omit the channel variables.
* `python scripts/profile.py` measures a disposable software fixture. For the optional digits workload install with `MYOBENCH_PROFILE=1 ./scripts/setup.sh`. Use `python -c 'from myobench.performance import profile, Profile; print(profile(Profile(device="auto")))' `. Keep MYOBENCH_PROFILE=1 on subsequent setup and startup calls to retain Torch. In PowerShell, set `$env:MYOBENCH_PROFILE="1"` before running `.\run.ps1 setup`. The profiler tries CUDA, then MPS, then CPU. An accelerator needs a compatible PyTorch build, hardware and drivers. Settings shows the detected profiler backend and fallback reason. The clinical and statistical engine always uses CPU float64. GPU utilization remains unavailable.
* Imports are capped at 16 MB, 100,000 rows, 128 columns and one million cells. Use single-sheet, value-only XLSX. The table uses server-side pages of 40 rows. With over 16 columns, the browser renders columns near the viewport. Enable **Render all columns** for uninterrupted keyboard and screen reader access. Parsing and some numerical operations materialize the bounded table. Settings limit background concurrency and paginated DuckDB query memory. No process-wide memory ceiling is imposed. Cancelling an active job discards its result after the current numerical call returns.
* General imports and numerical previews do not automatically create experiments. Save an experiment to preserve a calculation and its environment. The PDF renderer limits each section to 500 rows and long cells to 900 characters. Full results are in JSON and CSV.
* The registry is a snapshot. Coding lengths, organ involvement and research status are unavailable where the sources were not extracted. No external registry is silently refreshed. There is no continuous clinical endpoint meta-analysis or automatic pooling of heterogeneous studies.

If setup fails, check available disk space, supported Node and Python versions with `python scripts/run.py doctor`, and the network on first installation. If the UI is stale, rebuild with `python scripts/run.py build` and restart. For a failed job inspect the saved error, inputs and assumptions. If a dataset hash changes, recover the original workspace from a known backup.

## Project resources

See [architecture](ARCHITECTURE.md), [repository tree](docs/TREE.md), [test results](TEST_RESULTS.md), [decisions](DECISIONS.md) and [contribution guidelines](CONTRIBUTING.md). Contributions should preserve independent review, traceable aggregate data and numerical tests. The code is available under the [MIT license](LICENSE). Third-party publications and datasets retain their own terms.
