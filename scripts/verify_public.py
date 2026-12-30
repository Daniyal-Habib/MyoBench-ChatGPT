"""Rebuild the publication count projection in memory and verify the bundled snapshot."""

import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import httpx

REV = "fc7c38933b445eb54985014f2b8917606462eec1"
SOURCE = f"https://raw.githubusercontent.com/evancollins1/LNPDB/{REV}/data/LNPDB_for_LiON/LNPDB.csv"
HASH = "3493f27306419facd0958589030ed37f272f05c81ad47dd7bc1b8ce0284a57b3"
SIZE = 20_118_803
ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "benchmarks/lnpdb-publications.json"


def counts(payload: bytes) -> tuple[Counter[str], int]:
    """Count citation identifiers only. Do not persist source records or their order."""
    if len(payload) != SIZE or hashlib.sha256(payload).hexdigest() != HASH:
        raise ValueError("Unexpected LNPDB version or content hash")
    reader = csv.reader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader)
    if header.count("Publication_PMID") != 1:
        raise ValueError("Expected one publication identifier column")
    index = header.index("Publication_PMID")
    result: Counter[str] = Counter()
    absent = 0
    for row in reader:
        if len(row) != len(header):
            raise ValueError("Ragged CSV")
        key = row[index].strip()
        if re.fullmatch("[1-9][0-9]{0,8}", key):
            result[key] += 1
        elif key in ("", "NA"):
            absent += 1
        else:
            raise ValueError("Unexpected PMID field")
    return result, absent


def project(payload: bytes, years: dict[str, int]) -> dict[str, Any]:
    """Join a separately reviewed year lookup by PMID, preserving missing years."""
    per_paper, missing = counts(payload)
    if not set(years) <= per_paper.keys():
        raise ValueError("Unmatched PMID in year lookup")
    return dict(
        source=SOURCE,
        version=REV,
        source_sha256=HASH,
        license="MIT",
        retrieved="2026-12-29",
        citation="https://doi.org/10.1038/s41467-026-68818-1",
        year_source="https://www.ebi.ac.uk/europepmc/webservices/rest/search",
        year_field="MED record pubYear, keyed by EXT_ID. Missing joins remain null.",
        records=per_paper.total() + missing,
        unattributed=missing,
        rows=[dict(pmid=k, year=years.get(k), records=per_paper[k]) for k in sorted(per_paper, key=int)],
    )


def download() -> bytes:
    """Explicit, bounded retrieval from the pinned upstream GitHub repository only."""
    buf = bytearray()
    with httpx.stream("GET", SOURCE, timeout=60) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes(65536):
            if len(buf) + len(chunk) > SIZE:
                raise ValueError("CSV exceeds reviewed size")
            buf.extend(chunk)
    return bytes(buf)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--csv", type=Path, help="Local copy of the exact upstream CSV")
    source.add_argument("--download", action="store_true", help="Download the pinned CSV into memory")
    args = parser.parse_args()
    if args.csv and (not args.csv.is_file() or args.csv.stat().st_size != SIZE):
        parser.error("Use the pinned CSV in its original encoding")
    snapshot = json.loads(SNAPSHOT.read_bytes())
    years = {r["pmid"]: r["year"] for r in snapshot["rows"] if r["year"] is not None}
    rebuilt = project(args.csv.read_bytes() if args.csv else download(), years)
    if snapshot != rebuilt:
        raise ValueError("Bundled projection differs from upstream")
    print(
        json.dumps(
            dict(
                sha256=HASH,
                records=rebuilt["records"],
                papers=len(rebuilt["rows"]),
                missing_pmid=rebuilt["unattributed"],
                year_lookup="frozen metadata",
            )
        )
    )


if __name__ == "__main__":
    main()
