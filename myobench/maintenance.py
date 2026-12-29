"""Local maintenance. Restore only into a new directory. Stop writers before backup."""

from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing
import argparse
import sqlite3
import shutil
import json
import hashlib
import re

from .catalog import home

ALLOWED = re.compile(
    r"(?:(?:datasets|experiments)\.sqlite3|imports/[a-z0-9][a-z0-9._-]{0,79}\.json|blobs/[a-f0-9]{32,64}\.(?:parquet|original))"
)


def _hash(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def backup(destination: Path) -> int:
    """Create a checksummed, portable directory with SQLite snapshots and immutable blobs."""
    source = home().resolve()
    destination = destination.resolve()
    if destination.is_relative_to(source) or destination.exists():
        raise ValueError("Use a new folder outside the current workspace")
    with TemporaryDirectory(dir=destination.parent) as temp:
        target = Path(temp) / "snapshot"
        target.mkdir(mode=0o700)
        manifest = {}
        for file in source.rglob("*"):
            name = file.relative_to(source).as_posix()
            if not ALLOWED.fullmatch(name) or not file.is_file():
                continue
            if file.is_symlink() or not file.resolve().is_relative_to(source):
                raise ValueError("Unexpected symbolic link")
            new = target / name
            new.parent.mkdir(exist_ok=True)
            if name.endswith(".sqlite3"):
                with (
                    closing(sqlite3.connect(file.resolve().as_uri() + "?mode=ro", uri=True)) as src,
                    closing(sqlite3.connect(new)) as dest,
                ):
                    src.backup(dest)
            else:
                shutil.copyfile(file, new)
            manifest[name] = _hash(new)
        if not manifest:
            raise ValueError("No local records to back up")
        (target / "manifest.json").write_text(json.dumps(manifest, indent=2))
        target.rename(destination)
    return len(manifest)


def restore(source: Path, destination: Path) -> int:
    """Verify all files before making a restored directory visible."""
    if destination.exists():
        raise ValueError("Refusing to replace an existing data directory")
    manifest = json.loads((source / "manifest.json").read_text())
    if not manifest or not isinstance(manifest, dict):
        raise ValueError("Invalid backup")
    with TemporaryDirectory(dir=destination.parent) as temp:
        target = Path(temp) / "restored"
        target.mkdir(mode=0o700)
        for name, expected in manifest.items():
            if not ALLOWED.fullmatch(name) or not (source / name).resolve().is_relative_to(
                source.resolve()
            ):
                raise ValueError("Invalid backup filename")
            new = target / name
            new.parent.mkdir(exist_ok=True)
            shutil.copyfile(source / name, new)
            if _hash(new) != expected:
                raise ValueError("Backup integrity failure")
        target.rename(destination)
    return len(manifest)


def main() -> None:
    """Manage workspaces using explicit local paths and no HTTP filesystem access."""
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("backup").add_argument("directory", type=Path)
    r = subs.add_parser("restore")
    r.add_argument("source", type=Path)
    r.add_argument("directory", type=Path)
    subs.add_parser("clear-previews")
    args = parser.parse_args()
    if args.command == "backup":
        print("Files saved", backup(args.directory))
    elif args.command == "restore":
        print("Files restored", restore(args.source, args.directory.resolve()))
    else:
        for path in (home() / "staging").glob("*"):
            if path.is_file() and re.fullmatch(
                r"[0-9a-f]{32}\.(csv|tsv|xlsx|json|jsonl|parquet)", path.name
            ):
                path.unlink()


if __name__ == "__main__":
    main()
