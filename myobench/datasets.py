"""Bounded, local-only previews, immutable imports and paged analytical tables."""

from __future__ import annotations
import csv
import hashlib
import io
import json
import math
import os
import re
import sqlite3
import uuid
import zipfile
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping
from tempfile import NamedTemporaryFile
import numpy as np
import polars as pl
from . import catalog
from .sample import is_sample
from .contracts import ColumnRole, ImportRequest

MAX_BYTES = 16_000_000
MAX_ROWS = 100_000
MAX_CELLS = 1_000_000
MAX_COLUMNS = 128
MAX_EXPANDED = 48_000_000
Record = dict[str, Any]


def _db() -> sqlite3.Connection:
    db = sqlite3.connect(catalog.home() / "datasets.sqlite3", timeout=10)
    db.execute("""CREATE TABLE IF NOT EXISTS dataset_versions(
        id TEXT PRIMARY KEY, family TEXT NOT NULL, version TEXT NOT NULL,
        metadata TEXT NOT NULL, quality TEXT NOT NULL, UNIQUE(family,version))""")
    return db


def _columns(names: Iterable[str]) -> list[str]:
    cols = list(names)
    if not 1 <= len(cols) <= MAX_COLUMNS or any(
        not isinstance(c, str)
        or not c.strip()
        or len(c) > 120
        or c != c.strip()
        or not c.isprintable()
        or c.lower() in {"__proto__", "constructor", "prototype"}
        for c in cols
    ):
        raise ValueError("Expected 1–128 printable column names without surrounding spaces")
    if len({c.casefold() for c in cols}) != len(cols):
        raise ValueError("Duplicate column names")
    return cols


def _clean(v: Any) -> str | None:
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, float) and not math.isfinite(v):
        raise ValueError("Non-finite values are invalid")
    if not isinstance(v, (int, float, str, date)):
        raise ValueError("Only flat scalar values are supported")
    if len(str(v)) > 8192 or "\x00" in str(v):
        raise ValueError("Invalid or oversized cell")
    return str(v)


def _records(cols: list[str], records: Iterable[Iterable[Any]]) -> pl.DataFrame:
    cols = _columns(cols)
    rows = []
    for i, r in enumerate(records, 1):
        if i > MAX_ROWS or i * len(cols) > MAX_CELLS:
            raise ValueError("Table exceeds 100,000 rows or one million cells")
        items = [_clean(x) for x in r]
        if len(items) != len(cols):
            raise ValueError(f"Column count mismatch at data row {i}")
        rows.append(items)
    if not rows:
        raise ValueError("No observations")
    return pl.DataFrame(rows, schema={c: pl.String for c in cols}, orient="row")


def _object(pairs: list[tuple[str, Any]]) -> Record:
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate JSON keys")
    return dict(pairs)


def _decode(data: bytes, ext: str) -> tuple[pl.DataFrame, Record]:
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("File must be 1–16,000,000 bytes")
    details: Record = {"format": ext, "encoding": "binary", "delimiter": None}
    stream = io.BytesIO(data)
    if ext == "xlsx":
        import openpyxl

        with zipfile.ZipFile(stream) as z:
            if len(z.infolist()) > 500 or sum(e.file_size for e in z.infolist()) > MAX_EXPANDED:
                raise ValueError("Workbook too large")
        book = openpyxl.load_workbook(stream, read_only=True, keep_links=False)
        try:
            if len(book.worksheets) != 1:
                raise ValueError("Import a single worksheet")
            sheet = book.worksheets[0]
            if (sheet.max_row or 0) > MAX_ROWS + 1 or (sheet.max_column or 0) > MAX_COLUMNS:
                raise ValueError("Oversized worksheet")

            def xrows() -> Iterable[list[Any]]:
                for row in sheet.iter_rows():
                    if any(x.data_type in {"e", "f"} for x in row):
                        raise ValueError("Convert formulas to values and resolve Excel errors")
                    yield [x.value for x in row]

            records = iter(xrows())
            return _records(next(records, []), records), details
        finally:
            book.close()
    if ext == "parquet":
        import pyarrow.parquet as pq
        import pyarrow as pa

        pf = pq.ParquetFile(
            stream, thrift_string_size_limit=1_000_000, thrift_container_size_limit=20_000
        )
        meta = pf.metadata
        if (
            meta.num_rows > MAX_ROWS
            or meta.num_rows * meta.num_columns > MAX_CELLS
            or sum(meta.row_group(i).total_byte_size for i in range(meta.num_row_groups)) > MAX_EXPANDED
        ):
            raise ValueError("Parquet table too large")
        names = _columns(pf.schema_arrow.names)
        if any(pa.types.is_nested(f.type) or pa.types.is_dictionary(f.type) for f in pf.schema_arrow):
            raise ValueError("Flat, non-dictionary Parquet columns required")

        def batches() -> Iterable[list[Any]]:
            for b in pf.iter_batches(batch_size=2048):
                for r in b.to_pylist():
                    yield list(r.values())

        return _records(names, batches()), details
    if ext not in {"csv", "tsv", "json", "jsonl"}:
        raise ValueError("Expected CSV, TSV, JSON, JSONL, XLSX or Parquet")
    encoding = (
        "utf-16"
        if data.startswith((b"\xff\xfe", b"\xfe\xff"))
        else "utf-8-sig"
        if data.startswith(b"\xef\xbb\xbf")
        else "utf-8"
    )
    try:
        text = data.decode(encoding)
    except UnicodeDecodeError:
        if ext not in {"csv", "tsv"}:
            raise
        encoding = "cp1252"
        text = data.decode(encoding)
    details["encoding"] = encoding
    if ext in {"csv", "tsv"}:
        try:
            sep = csv.Sniffer().sniff(text[:8192], delimiters=",;\t|").delimiter
        except csv.Error:
            sep = "\t" if ext == "tsv" else ","
        details["delimiter"] = sep
        reader = csv.reader(io.StringIO(text, newline=""), delimiter=sep, strict=True)
        return _records(next(reader, []), reader), details
    items = (
        json.loads(text, object_pairs_hook=_object)
        if ext == "json"
        else [json.loads(s, object_pairs_hook=_object) for s in text.splitlines() if s.strip()]
    )
    if (
        not isinstance(items, list)
        or not 0 < len(items) <= MAX_ROWS
        or any(not isinstance(r, dict) for r in items)
    ):
        raise ValueError("Expected a nonempty JSON array of flat objects or JSONL records")
    names = _columns(dict.fromkeys(k for r in items for k in r))
    return _records(names, ([r.get(k) for k in names] for r in items)), details


def _parse(data: bytes, ext: str) -> tuple[pl.DataFrame, Record]:
    try:
        return _decode(data, ext)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Invalid or unsupported table format") from exc


def _check_rows(invalid: pl.Series, message: str) -> None:
    """Reference the first ten failing data rows, excluding the header."""
    if invalid.any():
        raise ValueError(f"{message} at rows {(invalid.arg_true()[:10] + 1).to_list()}")


def _typed(frame: pl.DataFrame, types: Mapping[str, str]) -> pl.DataFrame:
    result = {}
    for name in frame.columns:
        s = frame[name]
        if types.get(name) == "text":
            result[name] = s
            continue
        x = s.str.strip_chars().cast(pl.Float64, strict=False)
        invalid = x.is_null() & s.is_not_null()
        _check_rows(~x.is_finite(), f"{name}: non-finite number")
        if types.get(name) == "number":
            _check_rows(invalid, f"{name}: invalid numbers. Use plain numeric values without units")
        preserve_ids = s.str.contains(r"^[+-]?(0[0-9]+|[0-9]{16,})$").any()
        result[name] = (
            s
            if invalid.any() or (name not in types and (preserve_ids or x.null_count() == len(x)))
            else x
        )
    return pl.DataFrame(result)


def _mapped(frame: pl.DataFrame, request: ImportRequest) -> pl.DataFrame:
    """Enforce only explicitly selected roles, regardless of the initial UI preset."""
    roles = request.roles
    types: dict[str, str] = dict(request.types)
    for role, name in roles.items():
        if name not in frame.columns:
            raise ValueError(f"{role}: unknown column {name!r}. Use its name after renaming.")
        if role == "group":
            # Retain leading zeroes in identifiers unless a numeric type was selected.
            types.setdefault(name, "text")
            continue
        expected = "text" if role == "unit" else "number"
        if types.setdefault(name, expected) != expected:
            raise ValueError(f"{name}: {role} requires type {expected}")

    typed = _typed(frame, types)
    limits: dict[ColumnRole, int] = {"denominator": 2**53 - 1, "year": 9999}
    for role, limit in limits.items():
        if role in roles:
            name = roles[role]
            values = typed[name]
            _check_rows(
                (values != values.floor()) | (values < 1) | (values > limit),
                f"{name}: {role} requires a positive integer from 1 to {limit}",
            )
    if request.preset == "counts" and "metric" in roles:
        name = roles["metric"]
        counts = typed[name]
        _check_rows(
            (counts < 0) | (counts != counts.floor()) | (counts > 2**53 - 1),
            f"{name}: event counts must be nonnegative whole numbers within exact integer range",
        )
        if "denominator" in roles:
            denominator = roles["denominator"]
            _check_rows(
                counts > typed[denominator], f"{name}: event count exceeds denominator {denominator}"
            )
    if "lower" in roles and "upper" in roles:
        low, high = roles["lower"], roles["upper"]
        _check_rows(typed[low] > typed[high], f"{low}: lower bound exceeds upper bound {high}")

    # A confidence interval may legitimately exclude the point estimate. Only
    # compare its dimensions and the order of the two supplied limits here.
    expected_unit = None
    measures: tuple[ColumnRole, ...] = ("metric", "lower", "upper")
    for role in measures:
        if role in roles and (declared := request.units.get(roles[role])):
            if expected_unit and declared != expected_unit:
                raise ValueError(
                    f"{roles[role]}: unit {declared!r} conflicts with {expected_unit!r}. "
                    "Metric and interval units must match exactly."
                )
            expected_unit = declared
    if "unit" in roles:
        name = roles["unit"]
        labels = typed[name].str.strip_chars()
        if expected_unit is None and labels.null_count() < len(labels):
            expected_unit = str(labels.drop_nulls().first())
        if expected_unit is not None:
            _check_rows(
                labels != expected_unit,
                f"{name}: inconsistent units. Expected {expected_unit!r}. Split or convert units",
            )
        typed = typed.with_columns(labels)
    return typed


def _numeric(frame: pl.DataFrame) -> list[str]:
    return [c for c, t in frame.schema.items() if t.is_numeric()]


def quality(frame: pl.DataFrame, *, summarize: bool = True, unit_column: str | None = None) -> Record:
    """Profile all rows, retaining missingness and one-based flagged row references."""
    cols = {}
    warnings = []
    total_missing = 0
    for field in frame.columns:
        if field == unit_column or field.casefold() in {"unit", "units"}:
            units = frame[field].drop_nulls()
            if units.n_unique() > 1 or len(units) != frame.height:
                summarize = False
                warnings.append(
                    f"{field}: mixed or missing units. Numeric summaries withheld until verified."
                )
    for name in frame.columns:
        s = frame[name]
        v = s.drop_nulls()
        count = len(v)
        n_unique = v.n_unique()
        missing = s.null_count()
        total_missing += missing
        if missing:
            warnings.append(f"{name}: {missing} missing cells. No values imputed.")
        item = dict(
            count=count,
            missing=missing,
            missing_percent=100 * missing / frame.height,
            unique=n_unique,
            constant=n_unique == 1,
            missing_rows=(s.is_null().arg_true()[:50] + 1).to_list(),
        )
        if summarize and s.dtype.is_numeric() and count:
            x = v.to_numpy()
            with np.errstate(all="raise"):
                try:
                    q1, med, q3 = np.quantile(x, [0.25, 0.5, 0.75])
                    d = 1.5 * (q3 - q1)
                    out = (s < q1 - d) | (s > q3 + d)
                    item.update(
                        min=float(x.min()),
                        max=float(x.max()),
                        mean=float(np.mean(x)),
                        median=float(med),
                        q1=float(q1),
                        q3=float(q3),
                        outliers=int(out.sum()),
                        outlier_rows=(out.arg_true()[:50] + 1).to_list(),
                    )
                    if out.any():
                        warnings.append(
                            f"{name}: {out.sum()} outside 1.5 IQR fences. Retained for review."
                        )
                except FloatingPointError as exc:
                    raise ValueError(f"{name}: measurements exceed numerical range") from exc
        elif s.dtype == pl.String:
            numeric = v.cast(pl.Float64, strict=False)
            if 0 < numeric.null_count() < count:
                bad = s.is_not_null() & s.cast(pl.Float64, strict=False).is_null()
                item["mixed_type_rows"] = (bad.arg_true()[:50] + 1).to_list()
                warnings.append(
                    f"{name}: mixed numbers and text. Check mapping before numerical analysis."
                )
        cols[name] = item
    dup = frame.is_duplicated()
    duplicates = frame.height - frame.unique().height
    if duplicates:
        warnings.append(f"{duplicates} duplicate rows retained. Independence is uncertain.")
    return dict(
        row_count=frame.height,
        column_count=frame.width,
        missing=total_missing,
        duplicates=duplicates,
        duplicate_rows=(dup.arg_true()[:50] + 1).to_list(),
        columns=cols,
        warnings=warnings,
        completeness=1 - total_missing / (frame.height * frame.width),
    )


def _folder(name: str) -> Path:
    folder = catalog.home() / name
    folder.mkdir(exist_ok=True, mode=0o700)
    return folder


def preview(filename: str, data: bytes) -> Record:
    """Validate and stage a file under an opaque token. Never trust its path."""
    if not filename or any(c in filename for c in "/\\\0") or len(filename) > 255:
        raise ValueError("Invalid file name")
    ext = Path(filename).suffix.lower()[1:]
    frame, details = _parse(data, ext)
    df = _typed(frame, {})
    report = quality(df)
    token = uuid.uuid4().hex + "." + ext
    path = _folder("staging") / token
    with path.open("xb") as f:
        f.write(data)
    return dict(
        token=token,
        columns=df.columns,
        rows=df.head(10).to_dicts(),
        quality=report,
        types={k: "number" if k in _numeric(df) else "text" for k in df.columns},
        **details,
    )


def _persist(request: ImportRequest) -> Record:
    if not re.fullmatch(r"[a-f0-9]{32}\.(csv|tsv|jsonl?|xlsx|parquet)", request.token):
        raise ValueError("Invalid preview token")
    stage = _folder("staging") / request.token
    if not stage.is_file():
        raise ValueError("Preview expired or already imported")
    raw = stage.read_bytes()
    df, details = _parse(raw, stage.suffix[1:])
    if set(request.mapping) - set(df.columns):
        raise ValueError("Unknown source column")
    cols = _columns([request.mapping.get(c, c) for c in df.columns])
    unknown = (set(request.units) | set(request.types)) - set(cols)
    if unknown:
        raise ValueError(f"Unknown mapped column(s) {sorted(unknown)}. Use names after renaming.")
    df.columns = cols
    df = _mapped(df, request)
    report = quality(df, unit_column=request.roles.get("unit"))
    report.update(roles=request.roles, preset=request.preset)
    uid = uuid.uuid4().hex
    family = uid
    if request.parent_id:
        parent = dataset(request.parent_id)
        family = str(parent.get("family", parent["id"]))
    original = hashlib.sha256(raw).hexdigest()
    meta = (
        request.model_dump(exclude={"token"})
        | details
        | dict(
            id=uid,
            family=family,
            columns=cols,
            numeric_columns=_numeric(df),
            row_count=df.height,
            created=datetime.now(timezone.utc).isoformat(),
            sha256=original,
            classification="User-imported observations",
            verification="Source and rights supplied by importer, unverified",
        )
    )
    if is_sample(raw):
        meta.update(
            category="Software demo",
            classification="Non-biological software demonstration",
            verification="Matched the bundled grid-count CSV",
            source="MyoBench examples/grid-counts.csv",
            license="MIT",
        )
    elif request.category == "Software demo":
        raise ValueError("Software demo is reserved for the bundled grid-count CSV")
    folder = _folder("blobs")
    with NamedTemporaryFile(dir=folder, delete=False) as handle:
        df.write_parquet(handle, compression="zstd")
        tmp = Path(handle.name)
    meta["analytical_sha256"] = hashlib.sha256(tmp.read_bytes()).hexdigest()
    try:
        with closing(_db()) as db, db:
            db.execute(
                "INSERT INTO dataset_versions VALUES (?,?,?,?,?)",
                (uid, family, request.version, catalog.dump(meta), catalog.dump(report)),
            )
            blob = folder / (original + ".original")
            if not blob.exists():
                with blob.open("xb") as handle:
                    handle.write(raw)
            elif hashlib.sha256(blob.read_bytes()).hexdigest() != original:
                raise ValueError("Original checksum mismatch")
            os.replace(tmp, folder / (uid + ".parquet"))
    except sqlite3.IntegrityError as exc:
        raise ValueError("Version already exists for this dataset") from exc
    finally:
        tmp.unlink(missing_ok=True)
    stage.unlink(missing_ok=True)
    return meta


def _reference(key: str) -> tuple[Record, pl.DataFrame]:
    measured = catalog.measurements
    metadata: Record = {}
    created = next(iter(catalog.genes.values())).verified
    version = "1.0"
    classification = "Reference metadata"
    if key == catalog.AUDIT_ID:
        name = "Ensembl · Transcript audit"
        rows = [catalog.annotation_check(k) for k in measured]
        category = "Reference checks"
        source = "https://rest.ensembl.org/"
        license = "Ensembl · see source terms"
        units = {"reported_nt": "nt", "calculated_nt": "nt", "difference_nt": "nt"}
        classification = "Derived mathematical measurements"
        metadata = {
            "method": "Sum inclusive exon spans for each annotated primary transcript. Verify accession, non-overlap and reported length. No engineered constructs."
        }
    elif key == catalog.PUBLIC_ID:
        from .public_data import publication_data

        metadata, rows = publication_data()
        name = "LNPDB · Publication coverage"
        category = "Public metadata"
        source = metadata["citation"]
        version = metadata["version"]
        license = "MIT · Evan Collins, 2025"
        classification = "Derived publication counts"
        created = metadata["retrieved"]
        units = {"records": "records", "year": "year"}
    elif key in catalog.clinical:
        trial = catalog.clinical[key]
        rows = [r.model_dump() for r in trial.rows]
        name, source, license, version = trial.title, trial.source, trial.license, trial.version
        metadata = trial.model_dump(exclude={"rows"})
        category = "Clinical summaries"
        classification = "Published aggregate summaries"
        created = trial.source_meta["retrieved"]
        units = {
            "n": "cases" if trial.rows[0].statistic == "count" else "participants",
            "level": "fraction",
            "estimate": "per row",
            "sd": "per row",
            "lower": "per row",
            "upper": "per row",
        }
    elif key in measured:
        rows = measured[key]
        name = key.split("-")[1].upper() + " · " + rows[0]["transcript"]
        source = rows[0]["source"]
        license = "Ensembl · see source terms"
        category = "Measurements"
        units = {"value": "nt", "reported_total": "nt", "start": "bp", "end": "bp"}
        metadata = {
            "method": "Inclusive exon span, end minus start plus one",
            "transcript": rows[0]["transcript"],
        }
    elif key == "protein-properties":
        name = "UniProt · Protein properties"
        rows = [
            dict(
                symbol=g.symbol,
                protein=g.protein,
                uniprot_id=g.uniprot_id,
                protein_length=g.protein_length,
                mass_da=g.mass_da,
                source="https://www.uniprot.org/uniprotkb/" + g.uniprot_id,
            )
            for g in catalog.genes.values()
        ]
        units = {"mass_da": "Da", "protein_length": "aa"}
        source = "https://www.uniprot.org/"
        license = "CC-BY-4.0"
        category = "Molecular properties"
        metadata = {
            "method": "Canonical protein sequence properties, not experimental mass measurements"
        }
    else:
        report = catalog.catalog().get(key)
        if report is None:
            raise ValueError("Unknown dataset")
        rows = [x.model_dump() for x in report.rows]
        name = report.title
        source = report.source
        license = report.license
        category = report.modality
        version = report.version
        units = {
            "n": "count",
            "events": "count",
            "reported": report.unit,
            "lower": report.unit,
            "upper": report.unit,
            "prediction": "fraction",
        }
        metadata = report.model_dump(exclude={"rows"})
        created = report.source_meta.get("retrieved", "")
        classification = (
            "Reported experimental observations"
            if key in catalog.builtins
            else "User-imported observations"
        )
    df = pl.from_dicts(rows, infer_schema_length=None)
    meta = dict(
        id=key,
        name=name,
        source=source,
        license=license,
        category=category,
        version=version,
        units=units,
        metadata=metadata,
        classification=classification,
        created=created,
        columns=df.columns,
        numeric_columns=_numeric(df),
        row_count=df.height,
        sha256=catalog.digest(rows),
    )
    return meta, df


def dataset(dataset_id: str) -> Record:
    """Return versioned provenance without loading imported rows."""
    with closing(_db()) as db:
        result = db.execute("SELECT metadata FROM dataset_versions WHERE id=?", (dataset_id,)).fetchone()
    return json.loads(result[0]) if result else _reference(dataset_id)[0]


def frame(dataset_id: str) -> pl.DataFrame:
    """Load an analytical table only after matching its stored checksum."""
    meta = dataset(dataset_id)
    if "analytical_sha256" not in meta:
        return _reference(dataset_id)[1]
    raw = (_folder("blobs") / (dataset_id + ".parquet")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta["analytical_sha256"]:
        raise ValueError("Analytical table hash mismatch")
    return pl.read_parquet(io.BytesIO(raw))


def _page(
    dataset_id: str,
    offset: int = 0,
    limit: int = 50,
    search: str = "",
    sort: str = "",
    desc: bool = False,
) -> Record:
    if offset < 0 or not 1 <= limit <= 1000 or len(search) > 350:
        raise ValueError("Invalid page parameters")
    meta = dataset(dataset_id)
    if "analytical_sha256" in meta:
        import duckdb

        from . import storage, jobs

        storage.init()
        memory_mb = jobs.settings()["memory_mb"]
        # Readers see only the internal, typed Parquet artifact, never uploaded bytes.
        if not re.fullmatch("[0-9a-f]{32}", dataset_id):
            raise ValueError("Invalid dataset ID")
        path = _folder("blobs") / (dataset_id + ".parquet")
        with path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != meta["analytical_sha256"]:
                raise ValueError("Analytical table hash mismatch")
        cols = meta["columns"]
        if sort and sort not in cols:
            raise ValueError("Unknown sort field")
        # Only positional, generated aliases enter SQL. Values use placeholders.
        names = [f"c{i}" for i in range(len(cols))]
        base = " FROM read_parquet(?) AS tab(" + ",".join(names) + ")"
        args = [str(path)]
        if search:
            base += " WHERE " + " OR ".join(
                "contains(lower(CAST(" + n + " AS VARCHAR)), lower(?))" for n in names
            )
            args.extend([search] * len(cols))
        order = ""
        if sort:
            order = (
                " ORDER BY "
                + names[cols.index(sort)]
                + (" DESC" if desc else " ASC")
                + " NULLS LAST, row_number() over ()"
            )
        with duckdb.connect(
            config={
                "threads": "1",
                "memory_limit": f"{memory_mb}MB",
                "autoinstall_known_extensions": "false",
                "autoload_known_extensions": "false",
            }
        ) as conn:
            total = (
                conn.execute("SELECT count(*)" + base, args).fetchall()[0][0]
                if search
                else meta["row_count"]
            )
            page = conn.execute(
                "SELECT *" + base + order + " LIMIT ? OFFSET ?", [*args, limit, offset]
            ).fetchall()
        return dict(columns=cols, rows=[dict(zip(cols, r)) for r in page], total=total)
    df = frame(dataset_id)
    if search:
        df = df.filter(
            pl.any_horizontal(
                pl.all().cast(pl.String).str.to_lowercase().str.contains(search.lower(), literal=True)
            )
        )
    if sort:
        if sort not in df.columns:
            raise ValueError("Unknown sort field")
        df = df.sort(sort, descending=desc, nulls_last=True, maintain_order=True)
    return dict(columns=df.columns, rows=df.slice(offset, limit).to_dicts(), total=df.height)


def call(action: str, **params: Any) -> Record | list[Record]:
    """Dispatch typed dataset operations without exposing arbitrary paths or SQL."""
    if action == "preview":
        return preview(**params)
    if action == "import":
        return _persist(ImportRequest.model_validate(params))
    if action == "rows":
        return _page(**params)
    with closing(_db()) as db:
        if action == "datasets":
            keys = (
                list(catalog.studies())
                + [catalog.PUBLIC_ID, catalog.AUDIT_ID, "protein-properties"]
                + list(catalog.measurements)
            )
            return [_reference(k)[0] for k in keys] + [
                json.loads(x[0])
                for x in db.execute("SELECT metadata FROM dataset_versions ORDER BY rowid DESC")
            ]
        key = params.get("dataset_id")
        if not isinstance(key, str):
            raise ValueError("Missing dataset ID")
        meta = dataset(key)
        if action == "dataset":
            return meta
        if action == "quality":
            row = db.execute("SELECT quality FROM dataset_versions WHERE id=?", (key,)).fetchone()
            if key in catalog.clinical:
                result = quality(frame(key), summarize=False)
                result["warnings"].insert(
                    0,
                    "Cell availability only. SD and CI fields can be inapplicable. No pooled numerical summaries across endpoint units or visits.",
                )
                return result
            return json.loads(row[0]) if row else quality(frame(key))
        if action == "versions":
            family = meta.get("family", key)
            versions = [
                json.loads(r[0])
                for r in db.execute(
                    "SELECT metadata FROM dataset_versions WHERE family=? ORDER BY rowid DESC", (family,)
                )
            ]
            if not versions or versions[-1]["id"] != family:
                versions.append(dataset(family))
            return versions
    raise ValueError("Unknown dataset action")
