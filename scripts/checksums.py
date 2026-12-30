"""Verify offline evidence files. Only use --write after source and license review."""

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "benchmarks"
FILES = ("genes.json", "measurements.json", "reports.json", "lnpdb-publications.json", "LNPDB-LICENSE")


def manifest(root: Path) -> bytes:
    """Use binary reads and LF separators so Git checkouts agree across platforms."""
    return "".join(
        f"{hashlib.sha256((root / name).read_bytes()).hexdigest()}  {name}\n" for name in FILES
    ).encode("ascii")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Record a reviewed evidence revision.")
    args = parser.parse_args()
    path = ROOT / "SHA256SUMS"
    expected = manifest(ROOT)
    if args.write:
        path.write_bytes(expected)
    if path.read_bytes() != expected:
        sys.exit("Benchmark manifest mismatch. Review changed files and line endings.")
    print(f"Verified {len(FILES)} evidence files.")


if __name__ == "__main__":
    main()
