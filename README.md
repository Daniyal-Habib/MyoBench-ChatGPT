# MyoBench

**A local workbench for reproducible muscular dystrophy research.** Inspect a reported number, open its source, check the arithmetic and save the calculation with its assumptions and software environment.

MyoBench works with fixed aggregate evidence and published reference annotations. It supports retrospective analysis only. It does not design treatments, rank biological candidates, make clinical recommendations or predict delivery performance. The optional MCP server gives external clients read-only tools. The workbench runs without an account, AI model, cloud service or API key.

![MyoBench overview showing a confidence interval plot for SGCB and the study library](docs/overview.png)

## Start on macOS

Use an Apple Silicon Mac with Node.js 22 or newer, npm, curl and either uv or Python 3 with venv. The engine supports Python 3.11–3.13. When uv is missing, setup installs it in the repository's .tools folder. The first run needs network access for locked packages and, if necessary, a compatible Python. Allow several GB for installation and build caches. The target is 8 GB RAM or more, with 16 GB recommended. See [measured results](TEST_RESULTS.md) for what has been tested.

From the repository directory, run

```sh
./run.sh
```

The script checks tools, creates a local virtual environment, syncs uv.lock, migrates SQLite, verifies reference files, installs the npm lock, compiles the Next.js client, checks both HTTP surfaces and opens the browser. The static client and API use **one local origin** at [127.0.0.1:8000](http://127.0.0.1:8000/). Interactive [API documentation](http://127.0.0.1:8000/docs) is served locally. Press Control-C in that terminal or use `./scripts/stop.sh` from another terminal. If the port is occupied, use `MYOBENCH_PORT=8001 ./run.sh` and set the same variable for the stop command.

```sh
./scripts/doctor.sh                     # inspect local prerequisites
./scripts/setup.sh                      # install without starting
./scripts/build.sh                      # rebuild the UI
./scripts/dev.sh                        # start without opening a browser
source .venv/bin/activate               # enable CLI and Python examples below
```

After installation, the application uses local resources. To verify offline startup with the existing environment and unchanged lockfiles, use `UV_OFFLINE=1 npm_config_offline=true MYOBENCH_OPEN=0 ./run.sh`. Explicit publication links open external sources in your browser.

## Reproduce a published result

1. In **Gene Explorer**, open SGCB. Choose an Ensembl transcript and inspect its accession, length and reference. Protein information belongs to the canonical UniProt entry. A dash marks unavailable information.
2. In **Measurement Auditor**, choose the SGCB primary transcript. Select a bar segment to inspect a component. The auditor sums inclusive exon spans and compares the result with the annotated length. Type `knt` to view kilonucleotides. The auditor keeps nt, bp and aa distinct.
3. Under **Benchmarks**, choose LGMD R4, phase 1/2. The source is [Mendell et al., Table 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC10803256/). The first row reports 5 of 6 participants. The calculated 83.333…% agrees with the printed 83.3% at the publication's precision. Select a row or focus an interval and press Enter to see its inputs. The wide calculated interval reflects limited sample size.
4. Change the interval method from Wilson to exact. Under **Uncertainty**, inspect measurement availability and the alternate interval calculation. Published limits are only checked when both bounds, the method and level agree with the request.
5. Choose **Save experiment** and **Save & run**. Open the result in **Experiments** to inspect its events, source versions, output hash and warnings. Rerunning creates a linked record. Archive, restore, duplicate, rename, cancel or delete from this view.
6. In **Comparisons**, examine studies side by side. Method, cohort, time, normalization, independence and other checks can block statistical comparison. In **Pareto Analysis**, choose reporting dimensions and direction. Dominance refers to reporting or computational measurements only. There is no combined quality score.

![MyoBench measurement auditor with a real annotated transcript](docs/audit.png)

### Evidence inventory

The default catalog contains 13 gene records, 13 transcript accounting tables, one protein property table and ten extracts from eight publications, plus an annotation audit and citation coverage table. DMPK adds related-disease context to the 12 requested genes. AAV extracts cover SGCB and DMD. The AOC study concerns myotonic dystrophy type 1 and includes placebo participants. The LNP extract describes sample sizes in a DMD mouse study. It cannot establish an event rate. None of these source extracts supplies disjoint, held-out model predictions. Model calculations require suitable published inputs.

The [source ledger](benchmarks/sources.md) lists original publications and rights. Source review applies to these selected rows at the recorded retrieval date. Recheck subsequent corrections yourself. The [methods guide](SCIENTIFIC_METHODS.md) explains formulas, denominators, uncertainty and the distinction between experimental observations, published predictions and mathematical results.

## Clinical outcomes

Choose **Benchmarks** or **Uncertainty** and select a clinical study. The three additional extracts include 47 cohort and visit summaries. A single publication can have both an adverse event extract and a clinical extract.

|Study ID|Included observations|Interpretation|
|---|---|---|
|[sgcb-outcomes](https://doi.org/10.1038/s41591-023-02730-9)|38 SGCB, creatine kinase (CK), NSAD and timed function summaries|Means and SDs by cohort and visit. Cohort 2 has fewer participants at later visits.|
|[fortify](https://pubmed.ncbi.nlm.nih.gov/43164410/)|7 FKRP trial contrasts including CK, NSAD and walking velocity|Adjusted differences with published 95% or 99% limits. Endpoint sample sizes are unavailable in the abstract.|
|[embark-expression](https://doi.org/10.1038/s41591-024-03304-z)|2 micro-dystrophin biopsy summaries|EMBARK in DMD. The sample consists of 17 treated and 14 placebo participants.|

Choose an endpoint, then select a dot or table cell for the source location and original units. The chart and the table show the selected endpoint. Saving the experiment retains the entire extract. An SD measures spread. Only enable exploratory mean intervals when the stated assumptions are defensible. The engine never applies an event-rate formula to expression, changes, timed tests or adjusted differences.

![SGCB NSAD values with actual follow-up denominators](docs/clinical.png)

The three clinical extracts follow [ClinicalReport](data/schemas/ClinicalReport.json). They are curated snapshots. The reviewed CLI importer continues to accept count-based reports. The general import screen supports flat tables.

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

The [19 MCP tools](myobench/mcp_server.py) read existing data and run bounded computations. They cannot run arbitrary code, issue SQL, import local paths or change experiments. An external client can see the information it requests. Consider that client's data policy before connecting it. Use a separate MYOBENCH_HOME for a restricted evidence collection.

## Storage, backup and privacy

MyoBench binds to loopback. It has no login or multi-user isolation. Use a trusted local account and de-identified, non-sensitive inputs. It sends no datasets to remote services. Framework telemetry is disabled in the launch scripts. The default workspace is `~/.local/share/myobench`. Set `MYOBENCH_HOME` to the same absolute directory in all clients to share another workspace.

The workspace holds experiment and dataset SQLite files, immutable originals and Parquet in blobs, reviewed studies in imports and unconfirmed previews in staging. Retain a private backup of this directory. Stop all writers first. Use fresh destination names.

```sh
python -m myobench.maintenance backup ../myobench-backup
python -m myobench.maintenance restore ../myobench-backup ../myobench-restored
MYOBENCH_HOME="$(cd ../myobench-restored && pwd)" ./run.sh
```

Restore verifies checksums and refuses an existing destination. Only restore trusted backups. Unconfirmed previews and package caches are excluded. To discard staged previews, use `python -m myobench.maintenance clear-previews`. Backups contain data in clear text.

## Testing, performance and limitations

* Run `./scripts/test.sh` for Python, TypeScript and Vitest. Run `./scripts/build.sh` before browser tests. With Chrome installed use `(cd web && MYOBENCH_BROWSER=chrome npm run e2e)` and `BROWSER_CHANNEL=chrome node tests/e2e/workbench.cjs`. For Playwright Chromium install the browser locally and omit the channel variables.
* `python scripts/profile.py` measures a disposable software fixture. For the optional digits workload install with `MYOBENCH_PROFILE=1 ./scripts/setup.sh`. Use `python -c 'from myobench.performance import profile, Profile; print(profile(Profile(device="auto")))' `. Keep MYOBENCH_PROFILE=1 on subsequent setup and startup calls to retain Torch. Numerical biology uses CPU float64. GPU utilization is unavailable on this setup.
* Imports are capped at 16 MB, 100,000 rows, 128 columns and one million cells. Use single-sheet, value-only XLSX. The table uses server-side pages of 40 rows. With over 16 columns, the browser renders columns near the viewport. Enable **Render all columns** for uninterrupted keyboard and screen reader access. Parsing and some numerical operations materialize the bounded table. Settings limit background concurrency and paginated DuckDB query memory. No process-wide memory ceiling is imposed. Cancelling an active job discards its result after the current numerical call returns.
* General imports and numerical previews do not automatically create experiments. Save an experiment to preserve a calculation and its environment. The PDF renderer limits each section to 500 rows and long cells to 900 characters. Full results are in JSON and CSV.
* The registry is a snapshot. Coding lengths, organ involvement and research status are unavailable where the sources were not extracted. No external registry is silently refreshed. There is no continuous clinical endpoint meta-analysis or automatic pooling of heterogeneous studies.

If setup fails, check available disk space, supported Node and Python versions with `./scripts/doctor.sh`, and the network on first installation. If the UI is stale, rebuild with `./scripts/build.sh` and restart. For a failed job inspect the saved error, inputs and assumptions. If a dataset hash changes, recover the original workspace from a known backup.

## Project resources

See [architecture](ARCHITECTURE.md), [repository tree](docs/TREE.md), [test results](TEST_RESULTS.md), [decisions](DECISIONS.md) and [contribution guidelines](CONTRIBUTING.md). Contributions should preserve independent review, traceable aggregate data and numerical tests. The code is available under the [MIT license](LICENSE). Third-party publications and datasets retain their own terms.
