"""Local evidence catalog. No remote lookups or execution of submitted queries."""

import hashlib
import json
import os
import sqlite3
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter

from .schema import Gene, Report, Row, ClinicalReport

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "benchmarks"


def home() -> Path:
    p = Path(os.environ.get("MYOBENCH_HOME", Path.home() / ".local/share/myobench"))
    p.mkdir(parents=True, exist_ok=True, mode=0o700)
    return p


def dump(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=False)


def digest(value: Any) -> str:
    return hashlib.sha256(dump(value).encode()).hexdigest()


def verified(name: str) -> bytes:
    data = (REF / name).read_bytes()
    if (
        f"{hashlib.sha256(data).hexdigest()}  {name}"
        not in (REF / "SHA256SUMS").read_text().splitlines()
    ):
        raise ValueError("Reference checksum mismatch: " + name)
    return data


genes = {x.symbol: x for x in TypeAdapter(list[Gene]).validate_json(verified("genes.json"))}
_extracts = TypeAdapter(list[Report | ClinicalReport]).validate_json(verified("reports.json"))
builtins = {x.id: x for x in _extracts if isinstance(x, Report)}
clinical = {x.id: x for x in _extracts if isinstance(x, ClinicalReport)}
PUBLIC_ID = "lnpdb-coverage"
AUDIT_ID = "transcript-audit"
if len({r.id for r in _extracts}) != len(_extracts):
    raise ValueError("Repeated report identifier")
measurements: dict[str, list[dict]] = json.loads(verified("measurements.json"))
if any(r.gene not in genes for r in _extracts):
    raise ValueError("Registry mismatch")


def annotation_check(dataset_id: str) -> dict[str, Any]:
    """Cross-check only fixed Ensembl annotations against their annotated transcript."""
    records = measurements[dataset_id]
    gene = genes[dataset_id.removeprefix("length-").upper()]
    transcript = gene.transcripts[0]
    spans = sorted((r["start"], r["end"]) for r in records)
    if (
        not records
        or any(a <= 0 or a > b for a, b in spans)
        or any(a[1] >= b[0] for a, b in zip(spans, spans[1:]))
        or len({r["label"] for r in records}) != len(records)
        or any(
            r["transcript"] != transcript.accession
            or r["reported_total"] != transcript.length_nt
            or r["value"] != r["end"] - r["start"] + 1
            or r["unit"] != "nt"
            or r["total_unit"] != "nt"
            for r in records
        )
    ):
        raise ValueError("Inconsistent or overlapping exon annotations for " + gene.symbol)
    total = sum(b - a + 1 for a, b in spans)
    return dict(
        gene=gene.symbol,
        transcript=transcript.accession,
        exons=len(spans),
        reported_nt=transcript.length_nt,
        calculated_nt=total,
        difference_nt=total - transcript.length_nt,
        source=records[0]["source"],
        dataset=dataset_id,
    )


def catalog() -> dict[str, Report]:
    out = builtins.copy()
    for f in (home() / "imports").glob("*.json"):
        record = json.loads(f.read_bytes())
        r = Report.model_validate(record["report"])
        if (
            r.gene not in genes
            or r.id in out
            or r.id in clinical
            or r.id in {PUBLIC_ID, AUDIT_ID}
            or digest(r.model_dump()) != record["review"]["sha256"]
        ):
            raise ValueError("Invalid catalog entry")
        out[r.id] = r
    return out


def studies() -> dict[str, Report | ClinicalReport]:
    """Expose both schemas while keeping event-only code paths strictly typed."""
    return {**catalog(), **clinical}


def review(r: Report | ClinicalReport) -> dict:
    if r.id in builtins or r.id in clinical:
        return {
            "type": "Curated extract",
            "ledger": "benchmarks/sources.md",
            "sha256": digest((clinical[r.id] if r.id in clinical else builtins[r.id]).model_dump()),
        }
    f = home() / "imports" / (r.id + ".json")
    return json.loads(f.read_bytes())["review"] if f.exists() else {}


def from_table(records: list[dict]) -> Report:
    if not records or len(records) > 500:
        raise ValueError("Expected 1–500 rows")
    parts = []
    headers = []
    for record in records:
        head: dict[str, Any] = {}
        row: dict[str, Any] = {}
        for k, v in record.items():
            if v is None or v == "":
                continue
            if isinstance(v, str) and k in (
                "source_meta",
                "reported_metrics",
                "metric_tolerance",
                "predicted_class",
                "n",
                "events",
                "digits",
                "lower",
                "upper",
                "level",
                "reported",
                "prediction",
                "safety",
                "holdout",
                "independent",
                "assumptions",
            ):
                v = json.loads(v)
            (row if k in Row.model_fields else head)[k] = v
        headers.append(head)
        parts.append(row)
    if any(head != headers[0] for head in headers):
        raise ValueError("Inconsistent metadata or mixed units")
    return Report.model_validate({**headers[0], "rows": parts})


def read(path: Path) -> Report:
    if path.stat().st_size > 16_000_000:
        raise ValueError("File exceeds 16 MB")
    ext = path.suffix.lower()
    if ext == ".json":
        return Report.model_validate_json(path.read_bytes())
    if ext in (".csv", ".parquet"):
        import polars as pl

        df = (
            pl.read_csv(path, infer_schema=False, n_rows=501)
            if ext == ".csv"
            else pl.read_parquet(path, n_rows=501)
        )
        return from_table(df.to_dicts())
    if ext in (".db", ".sqlite", ".sqlite3"):
        db: Any = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        db.execute("PRAGMA trusted_schema=OFF")
    elif ext == ".duckdb":
        import duckdb

        db = duckdb.connect(
            str(path),
            read_only=True,
            config={"enable_external_access": "false", "memory_limit": "256MB", "threads": "1"},
        )
    else:
        raise ValueError("Unsupported file type")
    try:
        cur = db.execute("SELECT * FROM aggregates LIMIT 501")
        return from_table([dict(zip([c[0] for c in cur.description], row)) for row in cur.fetchall()])
    finally:
        db.close()


def register(path: Path, source: str, license: str, reviewer: str, attest: bool) -> Report:
    from datetime import datetime, timezone

    """Freeze a reviewed aggregate and its exact source file under the local workspace."""
    if path.stat().st_size > 16_000_000:
        raise ValueError("File exceeds 16 MB")
    payload = path.read_bytes()
    raw = hashlib.sha256(payload).hexdigest()
    r = read(path)
    if not attest or not reviewer.strip() or r.source != source or r.license != license:
        raise ValueError("Independent source and rights review required")
    if (
        r.gene not in genes
        or r.id in studies()
        or r.id in {PUBLIC_ID, AUDIT_ID}
        or r.id in measurements
        or r.id == "protein-properties"
    ):
        raise ValueError("Unknown gene or duplicate ID")
    if any(
        x.source == r.source and x.locator == r.locator and x.version == r.version
        for x in catalog().values()
    ):
        raise ValueError("Duplicate source extract")
    record = {
        "report": r.model_dump(),
        "review": dict(
            type="Local attestation",
            reviewer=reviewer,
            source=source,
            license=license,
            sha256=digest(r.model_dump()),
            file_sha256=raw,
            reviewed=datetime.now(timezone.utc).isoformat(),
        ),
    }
    if payload != path.read_bytes():
        raise ValueError("Source changed during import")
    blobs = home() / "blobs"
    blobs.mkdir(exist_ok=True, mode=0o700)
    original = blobs / (raw + ".original")
    if not original.exists():
        with original.open("xb") as saved:
            saved.write(payload)
    if original.read_bytes() != payload:
        raise ValueError("Source preservation failed")
    folder = home() / "imports"
    folder.mkdir(exist_ok=True)
    from tempfile import NamedTemporaryFile

    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder, delete=False) as tmp:
        tmp.write(dump(record))
    try:
        os.link(tmp.name, folder / (r.id + ".json"))
    finally:
        os.unlink(tmp.name)
    return r
