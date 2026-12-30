# Repository inventory

The source release contains 158 files. Local databases, uploaded tables, virtual environments, dependency caches and compiled assets stay outside the archive. See the [architecture](../ARCHITECTURE.md) for responsibilities and data flow.

```text
MyoBench/
├── .github/
│   └── workflows/
│       └── ci.yml
├── benchmarks/
│   ├── genes.json
│   ├── LNPDB-LICENSE
│   ├── lnpdb-publications.json
│   ├── measurements.json
│   ├── reports.json
│   ├── SHA256SUMS
│   └── sources.md
├── data/
│   ├── examples/
│   │   ├── README.md
│   │   ├── sgcb-measurements.csv
│   │   └── sgcb-measurements.json
│   └── schemas/
│       ├── ClinicalReport.json
│       ├── ExperimentRequest.json
│       ├── Gene.json
│       ├── ImportRequest.json
│       ├── ModelAuditRequest.json
│       └── Report.json
├── docs/
│   ├── audit.png
│   ├── clinical.png
│   ├── natural-history.png
│   ├── openapi.json
│   ├── overview.png
│   ├── public.png
│   └── TREE.md
├── examples/
│   ├── grid-counts.csv
│   └── README.md
├── migrations/
│   ├── versions/
│   │   └── v1.py
│   └── env.py
├── myobench/
│   ├── __init__.py
│   ├── analysis.py
│   ├── api.py
│   ├── catalog.py
│   ├── cli.py
│   ├── clinical.py
│   ├── contracts.py
│   ├── datasets.py
│   ├── evaluation.py
│   ├── exports.py
│   ├── jobs.py
│   ├── maintenance.py
│   ├── mcp_server.py
│   ├── model_audit.py
│   ├── performance.py
│   ├── public_data.py
│   ├── sample.py
│   ├── schema.py
│   ├── service.py
│   ├── statistics.py
│   ├── storage.py
│   └── verification.py
├── scripts/
│   ├── build.sh
│   ├── checksums.py
│   ├── common.sh
│   ├── contracts.py
│   ├── dev.sh
│   ├── doctor.sh
│   ├── profile.py
│   ├── run.py
│   ├── setup.sh
│   ├── stop.sh
│   ├── test.sh
│   ├── verify_clinical.py
│   └── verify_public.py
├── tests/
│   ├── e2e/
│   │   └── workbench.cjs
│   ├── fixtures/
│   │   ├── v0.2.0-intervals.json
│   │   └── v0.2.0.json
│   ├── test_agreement.py
│   ├── test_analysis.py
│   ├── test_catalog.py
│   ├── test_clinical_public.py
│   ├── test_compatibility.py
│   ├── test_contracts.py
│   ├── test_datasets.py
│   ├── test_evaluation.py
│   ├── test_interfaces.py
│   ├── test_jobs.py
│   ├── test_performance.py
│   ├── test_release_v3.py
│   ├── test_runtime.py
│   └── test_statistics.py
├── web/
│   ├── app/
│   │   ├── components/
│   │   │   ├── BackupGuide.tsx
│   │   │   ├── BenchmarkCompare.tsx
│   │   │   ├── BenchmarkWorkspace.tsx
│   │   │   ├── ClinicalOutcomes.tsx
│   │   │   ├── ColumnRolesEditor.tsx
│   │   │   ├── ComputeStatus.tsx
│   │   │   ├── DataQuality.tsx
│   │   │   ├── DatasetExplorer.tsx
│   │   │   ├── DatasetGrid.tsx
│   │   │   ├── DatasetImporter.tsx
│   │   │   ├── DatasetPicker.tsx
│   │   │   ├── Distribution.tsx
│   │   │   ├── ExperimentHistory.tsx
│   │   │   ├── GeneExplorer.tsx
│   │   │   ├── MeasurementAuditor.tsx
│   │   │   ├── ModelAudit.tsx
│   │   │   ├── MolecularProperties.tsx
│   │   │   ├── Overview.tsx
│   │   │   ├── ParetoView.tsx
│   │   │   ├── PublicCoverage.tsx
│   │   │   ├── RateOutcomes.tsx
│   │   │   ├── ReportBuilder.tsx
│   │   │   ├── StatisticalAnalysis.tsx
│   │   │   ├── StudyLibrary.tsx
│   │   │   ├── StudySelection.tsx
│   │   │   ├── StudyTable.tsx
│   │   │   └── WorkspaceSettings.tsx
│   │   ├── styles/
│   │   │   ├── base.css
│   │   │   ├── charts.css
│   │   │   ├── controls.css
│   │   │   ├── dialogs.css
│   │   │   ├── feedback.css
│   │   │   ├── forms.css
│   │   │   ├── importer.css
│   │   │   ├── layout.css
│   │   │   ├── navigation.css
│   │   │   ├── overview.css
│   │   │   ├── responsive.css
│   │   │   ├── status.css
│   │   │   ├── tables.css
│   │   │   └── theme.css
│   │   ├── charts.tsx
│   │   ├── datasetMapping.ts
│   │   ├── diagnostics.tsx
│   │   ├── globals.css
│   │   ├── icon.svg
│   │   ├── layout.tsx
│   │   ├── lib.tsx
│   │   └── page.tsx
│   ├── tests/
│   │   ├── ui.test.ts
│   │   └── workbench.spec.ts
│   ├── next-env.d.ts
│   ├── next.config.ts
│   ├── package-lock.json
│   ├── package.json
│   ├── playwright.config.ts
│   ├── postcss.config.mjs
│   └── tsconfig.json
├── .dockerignore
├── .gitattributes
├── .gitignore
├── ARCHITECTURE.md
├── CHANGELOG.md
├── CONTRACTS.md
├── CONTRIBUTING.md
├── DECISIONS.md
├── docker-compose.yml
├── Dockerfile
├── IMPLEMENTATION_PLAN.md
├── LICENSE
├── PROGRESS.md
├── pyproject.toml
├── README.md
├── run.ps1
├── run.sh
├── SCIENTIFIC_METHODS.md
├── TEST_RESULTS.md
└── uv.lock
```
