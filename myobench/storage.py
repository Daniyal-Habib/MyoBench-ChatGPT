"""SQLite lifecycle, schema upgrades, and reproducibility manifest."""

import fcntl
import hashlib
import os
import platform
import sqlite3
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import lru_cache
from importlib.metadata import distributions
from pathlib import Path

import psutil
from alembic.command import upgrade
from alembic.config import Config
from sqlalchemy import URL, create_engine

from .catalog import ROOT, catalog, digest, genes, home


def now() -> str:
    """UTC timestamp in ISO 8601."""
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def db() -> Iterator[sqlite3.Connection]:
    """Short transactions with foreign keys enforced on every connection."""
    conn = sqlite3.connect(home() / "experiments.sqlite3", timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


@lru_cache(maxsize=12)
def _initialize(path: Path, pid: int) -> None:
    with (path / ".migration.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        engine = create_engine(URL.create("sqlite", database=str(path / "experiments.sqlite3")))
        cfg = Config()
        cfg.set_main_option("script_location", str(ROOT / "migrations").replace("%", "%%"))
        with engine.begin() as conn:
            cfg.attributes["connection"] = conn
            upgrade(cfg, "head")
        engine.dispose()
        with db() as c:
            c.execute("PRAGMA journal_mode=WAL")
            c.executemany(
                "INSERT OR REPLACE INTO genes VALUES(?,?,?)",
                [(g.symbol, digest(g.model_dump()), g.reference) for g in genes.values()],
            )
            c.executemany(
                "INSERT OR REPLACE INTO studies VALUES(?,?,?,?,?)",
                [
                    (r.id, r.gene, r.version, digest(r.model_dump()), r.source)
                    for r in catalog().values()
                ],
            )
            for row in c.execute(
                "SELECT id,owner FROM experiments WHERE status IN ('queued','running')"
            ):
                if not psutil.pid_exists(row["owner"]):
                    c.execute(
                        "UPDATE experiments SET status='failed',error='Process interrupted',updated=? WHERE id=?",
                        (now(), row["id"]),
                    )
                    c.execute(
                        "INSERT INTO events(experiment_id,time,phase,data) VALUES(?,?,'failed','{}')",
                        (row["id"], now()),
                    )


def init() -> None:
    """Apply migrations once per data directory and process."""
    _initialize(home(), os.getpid())


@lru_cache
def environment() -> dict:
    """Record exact installed distributions and application source digests."""
    files = [*Path(__file__).parent.glob("*.py"), ROOT / "uv.lock", ROOT / "benchmarks/SHA256SUMS"]
    return dict(
        python=sys.version,
        platform=platform.platform(),
        packages={x.name: x.version for x in distributions()},
        files={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.exists()},
        schema=1,
        engine="0.1.0",
        precision="IEEE 754 float64",
    )
