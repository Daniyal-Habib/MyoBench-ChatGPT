# MyoBench 0.3.0 verification

Local checks on 30 December 2026 used macOS on Apple Silicon (Darwin arm64), Python 3.12.5, uv 0.14.0, Node.js 25.9.0, npm 11.12.1 and headless Chrome. The release uses [locked Python packages](uv.lock) and [locked web packages](web/package-lock.json).

## Release checks

|Check|Observed result|
|---|---|
|Default Python installation|211 passed in 8.76 s, 3 optional Torch cases skipped, 4 warnings.|
|Python with the optional Torch profile, `python -m pytest -q`|214 passed in 30.35 s, 4 warnings. This includes the default cases.|
|`uv lock --check`, `ruff check myobench tests scripts`, `mypy myobench scripts/run.py scripts/checksums.py scripts/verify_clinical.py`|Lock current, lint clean, 25 source files passed type checking.|
|`python scripts/contracts.py`, `python scripts/checksums.py`|Regenerated the six JSON schemas and OpenAPI document. All five files in the evidence manifest verified.|
|`python scripts/verify_clinical.py --directory <xml-directory>`|All six pinned XML digests and 19 selected source rows matched on both local files and a fresh explicit `--download`.|
|`MYOBENCH_PROFILE=1 UV_OFFLINE=1 npm_config_offline=true ./scripts/build.sh`|Next.js 16.5.3 built the static site using cached dependencies.|
|`cd web && npm run check && npm test`|TypeScript passed and all 8 Vitest cases passed.|
|`cd web && MYOBENCH_BROWSER=chrome npm run e2e`|12 Playwright workflows passed. They include CSV download and import, the agreement plot after a viewport resize, resetting the demo metadata for a new file and shared phenotype totals. The mobile natural-history case also confirmed that unsupported confidence intervals are withheld. The new cases checked import correction, CSV and JSON downloads, device reporting and backup commands, including a 390-pixel viewport.|
|`BROWSER_CHANNEL=chrome node tests/e2e/workbench.cjs`|Passed on a separate port with temporary storage. A saved comparison survived a server restart and its PDF downloaded.|
|Offline Bash launch and stop|With dependencies cached and automatic browser opening disabled, the static page and health check passed on an alternate loopback port. The first 0.3.0 build returned all 16 then-available extracts and MPS in Settings. The stop script shut down the process cleanly.|

During the initial 0.3.0 checks, the default workspace upgraded from 0.2.0 after fetching a missing build dependency. With 0.3.0 installed, the default launcher restarted with both package managers offline. The API served the updated schema and all 16 datasets exported quality diagnostics in both formats. The old seven records also matched the original 0.1.0 Git revision directly. All 112 original test cases are retained.

The four Python warnings came from Starlette and Typer deprecations and an unresolved `lifespan` type annotation in Pydantic Settings. Chrome tests emitted a Node warning about color settings.

## Clinical and compatibility checks

The [clinical and mapping tests](tests/test_release_v3.py) and [additional checks](tests/test_agreement.py) cover 19 new rows across 11 extracts. On macOS the default outputs and raw source objects for all 16 earlier records matched Git revision `f9cc916`. The new case counts reject invalid denominators, fractional cases, estimates of spread and overlapping category totals above the series size. The [source ledger](benchmarks/sources.md) identifies the article tables. The XML check compares the printed values, available SDs and endpoint counts with the curated rows and checks PMID, DOI, source link and license. Missing endpoint counts are curator decisions recorded in the ledger. These checks cannot verify individual records or reconstruct the original analyses.

|Extract|Check|
|---|---|
|`capn3-spirometry`|Both percent-predicted measurements retain their SDs. No endpoint denominator was given, so no interval was calculated.|
|`dysf-fvc`|Only the two visit means with n = 162 have enough information for exploratory t intervals. With the assumption enabled, both 90% intervals agreed with statsmodels. The paired change SD remains unknown.|
|`sgcg-fvc`|The printed percentage and respiratory subset of 48 were retained. No SD or percentage reference equation was supplied.|
|`capn3-ck`, `dysf-ck`, `ano5-ck`|The three means and SDs in U/L come from one study. The subgroup sizes, including two participants in the ANO5 subgroup, were not used as endpoint denominators.|
|`sgca-ck`, `sgcd-ck`|Two CK means in IU/L matched the source. Withheld intervals even with normality selected.|
|`col6a1-phenotypes`, `col6a2-phenotypes`, `col6a3-phenotypes`|Nine category counts matched the original gene-specific series. No population intervals were calculated.|

For the software fixture with paired ratios ½, 1 and 2, AFE was 1 and AAFE was the cube root of 4. Removing one pair produced a range from √2 to 2. Tests also rejected missing, nonpositive and mixed-unit pairs, mixed studies and mismatched cohorts. The geometry CSV was checked against fresh enumeration, imported, analyzed and saved with PDF and CSV output.

The [compatibility suite](tests/test_compatibility.py) checked the original raw records, validated inputs and default result hashes for all ten 0.2.0 extracts. All 39 operations across 36 previous API paths remain present. The expanded API has 42 operations on 39 paths. On macOS, all original default result hashes are checked exactly. Windows and Linux math libraries can differ at the last bits of SciPy binomial quantiles. Those platforms check each such bound against the archived value with an absolute tolerance of 10⁻¹² percentage points and require exact agreement for all other fields plus identical hashes on repeat runs. The archived hashes and production calculations are unchanged. All 19 MCP tool input schemas matched, with read-only annotations. Mapping checks covered final names after renaming, type conflicts, units, years, interval order, missing denominators and invalid values beyond the preview. API and CLI quality CSV downloads matched byte for byte.

## Device checks and platform limits

On the non-biological scikit-learn digits fixture, CPU and MPS each produced identical repeat predictions. Both differed from the float64 reference by a maximum of 8.63 × 10⁻⁸ in absolute probability, below the 10⁻⁵ tolerance. The [runtime tests](tests/test_runtime.py) also simulated unavailable backends, a timed-out probe and a failed CUDA execution. The failed execution reran on CPU with no accelerator memory reading.

Local tests used macOS. The [hosted workflow](https://github.com/Daniyal-Habib/MyoBench-ChatGPT/actions/workflows/ci.yml) runs Ubuntu, Windows, macOS and Docker checks. Browser tests run on macOS and Linux in CI. No physical NVIDIA GPU or dedicated 8 GB machine was tested. Responsive and keyboard checks provide partial coverage only. Historical timing measurements below were taken on earlier releases.

## Historical 0.2.0 verification

On the same Apple Silicon host and software versions described below, the release passed 112 pytest cases with the optional Torch profile, including CPU and MPS (11.41 s). A default installation passed 110 cases with the two optional device cases skipped. TypeScript, three Vitest cases, the production build, Ruff, mypy across 20 modules and the lock check passed. Six Playwright workflows passed in Chrome (12.2 s), including clinical source drill-down, a 390-pixel viewport check, LNPDB leave-one-out sensitivity, annual frontier selection, publication counts and transcript navigation. The independent browser workflow passed a server restart and PDF download. Existing upstream warnings remain.

The 17 additional pytest cases cover [clinical and public data](tests/test_clinical_public.py). The SGCB cohort mean interval agrees with an independent statsmodels calculation. Tests withhold estimates for missing denominators, very small groups and zero printed SDs, preserve signed changes, distinguish 95% from 99% published limits, block invalid objectives and compare annual omissions with enumerated totals. Clinical means and fitted contrasts are transcribed summaries. No individual trial data or fitted models were available for replication.

The pinned CSV verification reproduced 19,797 source records, 269 missing PMIDs and 19,528 rows associated with 42 PMID values. Of these, 19,028 rows contribute to annual comparisons. The existing SGCB event report retained its previous output hash. The running local API matched both new sample JSON exports. The earlier software timings below apply to the original release.

## Historical 0.1.0 verification

Local checks on 29 December 2026 used macOS on Apple Silicon (Darwin arm64), Python 3.12.5, uv 0.14.0, Node.js 25.9.0, npm 11.12.1 and headless Chrome. The project uses [locked Python packages](uv.lock) and [locked web packages](web/package-lock.json).

## Execution record

|Check|Observed result|
|---|---|
|Default `./scripts/test.sh`|93 pytest cases passed in 6.13 s. Two optional Torch cases skipped. TypeScript check and 3 Vitest cases passed.|
|`MYOBENCH_PROFILE=1 ./scripts/test.sh`|95 pytest cases passed in 12.15 s. TypeScript check and 3 Vitest cases passed. This includes the default cases.|
|`uv lock --check`, `ruff check myobench tests scripts`, `mypy myobench`|Lock current, lint clean, 18 Python modules checked successfully.|
|`./scripts/build.sh`|Next.js produced the static workbench.|
|`(cd web && MYOBENCH_BROWSER=chrome npm run e2e)`|4 Playwright workflows passed in 12.5 s. Navigation across 18 workspaces, themes, keyboard and narrow viewport, upload, filtering, calculations, intervals, a violin plot, 48-column virtualization and full rendering, history, PDF composition, Pareto inspection, missing data, SVG and PNG downloads.|
|`BROWSER_CHANNEL=chrome node tests/e2e/workbench.cjs`|Passed on a separate local port with disposable storage. The workflow restarted the backend, reopened a saved result and downloaded a PDF.|
|Startup and shutdown|Tested setup without preinstalled uv, launch, both HTTP health checks, offline restart after installation and the stop script. A saved summary of 10,000 software rows remained available.|
|Report inspection|Rendered and visually checked all six pages of an SGCB PDF. Verified that the exported JSON result, stored hash and a fresh calculation agreed.|

The Python tests exercise statistical reference values, units, invalid assumptions, reference provenance, file parsing, storage migrations, repeated calculations, concurrency, REST, CLI, stdio MCP, exports and backups. Three upstream deprecation warnings remain in the Starlette test client and Typer imports. See the [test modules](tests) for tolerances and fixtures. The browser checks used real local services. Manual and automated spot checks do not establish full assistive technology conformance. The hosted CI matrix, other operating systems, other Python versions and a dedicated 8 GB machine were not tested here.

## Reproduction of selected published values

These are accounting checks against the [source ledger](benchmarks/sources.md). Match counts use the source's printed precision. Multiple rows can refer to the same participants. No rows were pooled.

|Extract ID|Selected rows|Printed percentages checked|Matches|
|---|---:|---:|---:|
|sgcb-r4|12|12|12|
|embark|3|3|3|
|study-102|8|8|8|
|mini-dmd|9|9|9|
|ciffreo|9|9|9|
|marina|2|0|Unavailable|
|kenjo|3|0|Unavailable|

All 41 checkable percentages agreed. For [SGCB Table 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC10803256/), 5/6 yields 83.333…%, which rounds to 83.3%. The six participants and overlapping endpoints limit interpretation. Calculated binomial intervals are estimates. No extract supplied matching source intervals to verify. MARINA provides counts including placebo and Kenjo provides animal sample sizes only. None supplies eligible held-out model data. No therapeutic inference follows from these checks.

All 13 primary transcript component totals matched the corresponding annotated length, including 4,248 nt for SGCB. This checks arithmetic within an annotation snapshot. The observations and their terms are described in the [reference registry](benchmarks/sources.md#reference-registry).

## Local software measurements

Run `python scripts/profile.py` after activating the environment. It starts a temporary backend on loopback and uses two integer columns with 10,000 rows. These are two individual runs, with differing cache state and system load. They are neither performance guarantees nor research measurements.

|Operation|First run|Release check|
|---|---:|---:|
|Process start to first successful health response|2,035.83 ms|2,500.66 ms|
|Gene lookup|1.33 ms|5.23 ms|
|CSV preview and validation|239.01 ms|953.73 ms|
|Import confirmation|32.39 ms|43.32 ms|
|Sorted page of 50 rows|163.35 ms|296.84 ms|
|Column summary|49.92 ms|74.08 ms|
|Create draft|98.48 ms|5.31 ms|
|Enqueue job|5.87 ms|3.81 ms|
|PDF response|180.42 ms|364.59 ms|
|Highest sampled backend RSS|262.94 MiB|247.88 MiB|

Startup excludes installation and web compilation. Timings include HTTP overhead. RSS was sampled after requests, so brief peaks can be missed. A separate browser measurement on the 10,000-row fixture took 376 ms from confirmation to 40 rendered rows, including 43 ms from the page response through two animation frames. The UI paginates rows and virtualizes wide sets of columns.

The optional [profiler](myobench/performance.py) loads scikit-learn digits 0 and 1. Three repetitions on each device gave identical within-device outputs. CPU and MPS float32 each differed from the float64 reference by at most 8.63 × 10⁻⁸ in absolute probability, within the test tolerance of 10⁻⁵. One run sampled 308.84 MiB and 319.53 MiB peak child RSS respectively. GPU utilization was unavailable and remains null. These values characterize one non-biological software fixture.
