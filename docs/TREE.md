# Repository inventory

The source release contains 90 files. Local databases, uploaded tables, virtual environments, dependency caches and compiled assets stay outside the archive. See the [architecture](../ARCHITECTURE.md) for responsibilities and data flow.

```text
MyoBench/
├── .github/
│   └── workflows/
│       └── ci.yml
├── benchmarks/
│   ├── genes.json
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
│       ├── ExperimentRequest.json
│       ├── Gene.json
│       ├── ImportRequest.json
│       └── Report.json
├── docs/
│   ├── audit.png
│   ├── openapi.json
│   ├── overview.png
│   └── TREE.md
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
│   ├── contracts.py
│   ├── datasets.py
│   ├── evaluation.py
│   ├── exports.py
│   ├── jobs.py
│   ├── maintenance.py
│   ├── mcp_server.py
│   ├── performance.py
│   ├── schema.py
│   ├── service.py
│   ├── statistics.py
│   ├── storage.py
│   └── verification.py
├── scripts/
│   ├── build.sh
│   ├── common.sh
│   ├── contracts.py
│   ├── dev.sh
│   ├── doctor.sh
│   ├── profile.py
│   ├── setup.sh
│   ├── stop.sh
│   └── test.sh
├── tests/
│   ├── e2e/
│   │   └── workbench.cjs
│   ├── test_analysis.py
│   ├── test_catalog.py
│   ├── test_contracts.py
│   ├── test_datasets.py
│   ├── test_evaluation.py
│   ├── test_interfaces.py
│   ├── test_jobs.py
│   ├── test_performance.py
│   └── test_statistics.py
├── web/
│   ├── app/
│   │   ├── builder.tsx
│   │   ├── charts.tsx
│   │   ├── diagnostics.tsx
│   │   ├── globals.css
│   │   ├── icon.svg
│   │   ├── layout.tsx
│   │   ├── lib.tsx
│   │   ├── page.tsx
│   │   ├── research.tsx
│   │   └── workspace.tsx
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
├── .gitignore
├── ARCHITECTURE.md
├── CHANGELOG.md
├── CONTRACTS.md
├── CONTRIBUTING.md
├── DECISIONS.md
├── IMPLEMENTATION_PLAN.md
├── LICENSE
├── PROGRESS.md
├── pyproject.toml
├── README.md
├── run.sh
├── SCIENTIFIC_METHODS.md
├── TEST_RESULTS.md
└── uv.lock
```
