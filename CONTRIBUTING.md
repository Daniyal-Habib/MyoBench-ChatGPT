# Contributing to MyoBench

Use aggregate, de-identified records you have permission to share. Keep contributions within retrospective analysis. Do not submit participant-level data, confidential paths, credentials, sequences, therapeutic design or prospective prediction functionality.

## Development

Run `./scripts/setup.sh`, activate `.venv` with `source .venv/bin/activate` and use an isolated data directory while testing.

```sh
export MYOBENCH_HOME="$(mktemp -d)"
./scripts/test.sh
ruff check myobench tests
mypy myobench
./scripts/build.sh
MYOBENCH_OPEN=0 ./run.sh
```

See [architecture](ARCHITECTURE.md) and [contracts](CONTRACTS.md). Calculations belong in Python library functions. Keep external interfaces thin and share the same service across clients. Use type annotations, explicit unsupported cases and small unit tests. Pin changed dependencies and commit both manifests and updated locks. Keep data migrations additive where possible. Test migration and rollback on copies.

## Evidence changes

1. Open the original versioned source and check reuse terms. Retain minimal facts, stable identifiers, URL, locator, date, original units, study population, design, endpoint definition, denominator, method, uncertainty, license and limitations. Add a source entry in [the ledger](benchmarks/sources.md).
2. Extend the JSON snapshots in `benchmarks/` against [the schemas](myobench/schema.py). A gene needs its own record and supporting references. Preserve transcript accession versions. Include `length-<lowercase symbol>` in measurements only when every component and the reported total can be independently traced. Preserve unavailable values as null.
3. For a study use a new immutable ID and explicit version. Account for overlap, missing outcomes, the unit of observation and original rounding. Keep alternate extractions of the same source clearly identified. Never infer missing denominators.
4. Have an independent reviewer check the transformation, rights, citations and counts before replacing digests. From the repository root run `(cd benchmarks && shasum -a 256 genes.json measurements.json reports.json lnpdb-publications.json LNPDB-LICENSE > SHA256SUMS)`. Update tests including any snapshot-size assertions. Integrity hashes do not replace review.

## Adding methods and formats

For a numerical method specify units, estimand, assumptions, missing-data handling, uncertainty, edge cases and failure modes in [SCIENTIFIC_METHODS.md](SCIENTIFIC_METHODS.md). Add typed inputs in `contracts.py`, implement in the relevant numerical module and exercise the service and UI. Compare against hand calculations plus an independent numerical library at stated tolerances. Include constant, empty, non-finite, low-support and incompatible cases.

For file formats extend the bounded decoder in `datasets.py`. Retain original bytes and a deterministic analytical hash. Validate type, encoding, shape and resource use. Reject ambiguous columns, paths, active formulas and malformed payloads. Test preview, mapping, version history, round trips and defensive export.

## Pull requests

Describe the research question, affected modules, numerical changes and data migration impact. Include exact verification commands, operating system, test outcomes, known limitations and redacted screenshots for UI changes. Explain new dependencies, resource costs and any change to the offline boundary. Request scientific review for evidence or calculation changes. Use non-biological fixtures for synthetic test data and keep them outside the application catalog.
