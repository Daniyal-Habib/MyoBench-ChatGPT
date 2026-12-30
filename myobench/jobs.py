"""Immutable experiment snapshots, bounded execution and durable events."""

import json
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from . import __version__
from .catalog import PUBLIC_ID, studies, digest, dump, home, review
from .contracts import ACTIONS, ExperimentRequest, RenameRequest, SettingsRequest
from .storage import db, environment, now

_pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="myobench")
_gate = threading.Condition()
_active = 0


def _preferences(**params: Any) -> SettingsRequest:
    """Read scheduling defaults without starting the optional device probe."""
    with db() as c:
        if params:
            item = SettingsRequest.model_validate(params)
            c.execute("INSERT OR REPLACE INTO settings VALUES('defaults',?)", (item.model_dump_json(),))
        row = c.execute("SELECT value FROM settings WHERE key='defaults'").fetchone()
        return SettingsRequest.model_validate_json(row[0]) if row else SettingsRequest()


def settings(**params: Any) -> dict:
    """Return persisted local defaults and runtime capabilities."""
    from .performance import compute_info

    return _preferences(**params).model_dump() | dict(
        storage=str(home()),
        version=__version__,
        dependencies=environment()["packages"],
        compute=compute_info(),
    )


def snapshot(kind: str, params: dict) -> list[dict]:
    """Resolve identifiers to their immutable data version and source."""
    if "dataset_id" in params:
        from .datasets import dataset

        return [dataset(params["dataset_id"])]
    if kind == "pareto" and params["report_ids"] == [PUBLIC_ID]:
        from .datasets import dataset

        return [dataset(PUBLIC_ID)]
    reports = studies()
    ids = params.get("report_ids") or [params["report_id"]]
    if kind == "pareto" and set(params["dimensions"]) & {"latency_ms", "throughput", "peak_mb"}:
        from .performance import profiles

        available = {x["id"]: x for x in profiles()}
        if not set(ids) <= available.keys():
            raise ValueError("Unknown profiler IDs")
        return [
            dict(id=i, version="1", sha256=digest(available[i]), source="Local digits software profile")
            for i in ids
        ]
    if not set(ids) <= reports.keys():
        raise ValueError("Unknown report")
    return [
        dict(
            id=i,
            version=reports[i].version,
            sha256=digest(reports[i].model_dump()),
            source=reports[i].source,
            locator=reports[i].locator,
            license=reports[i].license,
            source_meta=reports[i].source_meta,
            review=review(reports[i]),
        )
        for i in ids
    ]


def _event(conn: Any, uid: str, phase: str, **data: Any) -> None:
    conn.execute(
        "INSERT INTO events(experiment_id,time,phase,data) VALUES(?,?,?,?)",
        (uid, now(), phase, dump(data)),
    )


def _parse(row: Any) -> dict:
    if row is None:
        raise ValueError("Experiment not found")
    item = dict(row)
    item.pop("owner", None)
    for name in ["params", "inputs", "environment", "result"]:
        if name in item and item[name] is not None:
            item[name] = json.loads(item[name])
    item["archived"] = bool(item["archived"])
    return item


def get(uid: str) -> dict:
    """Load one experiment including all inputs and its result."""
    with db() as c:
        return _parse(c.execute("SELECT * FROM experiments WHERE id=?", (uid,)).fetchone())


def create(request: ExperimentRequest, parent: str | None = None) -> dict:
    """Persist a validated draft and fully expanded numerical parameters."""
    params = ACTIONS[request.kind].model_validate(request.params).model_dump()
    inputs = snapshot(request.kind, params)
    uid = str(uuid.uuid4())
    stamp = now()
    with db() as c:
        c.execute(
            """INSERT INTO experiments(id,parent,name,kind,description,project,params,inputs,environment,created,updated,status)
  VALUES(?,?,?,?,?,?,?,?,?,?,?,'draft')""",
            (
                uid,
                parent,
                request.name,
                request.kind,
                request.description,
                request.project,
                dump(params),
                dump(inputs),
                dump(environment()),
                stamp,
                stamp,
            ),
        )
        _event(c, uid, "draft", config_hash=digest(params))
    return get(uid)


def _process(uid: str) -> None:
    from .service import call

    global _active
    with _gate:
        while _active >= _preferences().workers:
            _gate.wait(timeout=1)
        _active += 1
    start = time.perf_counter()
    try:
        with db() as c:
            if not c.execute(
                "UPDATE experiments SET status='running',updated=? WHERE id=? AND status='queued'",
                (now(), uid),
            ).rowcount:
                return
            _event(c, uid, "running")
        job = get(uid)
        inputs = snapshot(job["kind"], job["params"])
        if digest(job["inputs"]) != digest(inputs):
            raise ValueError("Input hash changed. Create a new draft after source review.")
        with db() as c:
            _event(c, uid, "validated", inputs=len(inputs))
        result = call(job["kind"], **job["params"])
        elapsed = time.perf_counter() - start
        output = digest(result)
        with db() as c:
            if c.execute(
                "UPDATE experiments SET result=?,output_hash=?,status='completed',elapsed=?,updated=? WHERE id=? AND status='running'",
                (dump(result), output, elapsed, now(), uid),
            ).rowcount:
                _event(c, uid, "completed", elapsed=elapsed, sha256=output)
    except Exception as exc:
        with db() as c:
            if c.execute(
                "UPDATE experiments SET status='failed',error=?,elapsed=?,updated=? WHERE id=? AND status='running'",
                (str(exc)[:500], time.perf_counter() - start, now(), uid),
            ).rowcount:
                _event(c, uid, "failed", reason=type(exc).__name__)
    finally:
        with _gate:
            _active -= 1
            _gate.notify_all()


def dispatch(action: str, experiment_id: str = "", **params: Any) -> dict | list:
    """Create, inspect, enqueue or manage an experiment. Reruns keep the previous record."""
    uid = experiment_id
    if action == "experiments":
        with db() as c:
            return [
                _parse(x)
                for x in c.execute(
                    "SELECT id,parent,name,kind,description,project,params,inputs,created,updated,status,archived,elapsed,error,output_hash FROM experiments ORDER BY created DESC"
                )
            ]
    if action == "batch":
        from pydantic import TypeAdapter, Field
        from typing import Annotated

        specs: list[ExperimentRequest] = TypeAdapter(
            Annotated[list[ExperimentRequest], Field(min_length=1, max_length=32)]
        ).validate_python(params["experiments"])
        for spec in specs:
            snapshot(spec.kind, ACTIONS[spec.kind].model_validate(spec.params).model_dump())
        return [dispatch("run", experiment_id=create(spec)["id"]) for spec in specs]
    if action == "create":
        return create(ExperimentRequest.model_validate(params))
    if action == "events":
        with db() as c:
            return [
                dict(r) | {"data": json.loads(r["data"])}
                for r in c.execute(
                    "SELECT * FROM events WHERE experiment_id=? AND seq>? ORDER BY seq",
                    (uid, params.get("since", 0)),
                )
            ]
    job = get(uid)
    if action == "experiment":
        return job
    if action == "duplicate" or (
        action == "run" and job["status"] in ("completed", "failed", "cancelled")
    ):
        dup = create(
            ExperimentRequest.model_validate({k: job[k] for k in ExperimentRequest.model_fields}), uid
        )
        if action == "duplicate":
            return dup
        uid = dup["id"]
    with db() as c:
        if action == "run":
            if not c.execute(
                "UPDATE experiments SET status='queued',updated=?,owner=?,environment=? WHERE id=? AND status='draft'",
                (now(), os.getpid(), dump(environment()), uid),
            ).rowcount:
                raise ValueError("Already queued or running")
            _event(c, uid, "queued")
        elif action == "cancel":
            if not c.execute(
                "UPDATE experiments SET status='cancelled',updated=? WHERE id=? AND status in ('running','queued')",
                (now(), uid),
            ).rowcount:
                raise ValueError("Only active jobs can be cancelled")
            _event(c, uid, "cancelled")
        elif action == "rename":
            c.execute(
                "UPDATE experiments SET name=?,updated=? WHERE id=?",
                (RenameRequest.model_validate(params).name, now(), uid),
            )
        elif action == "archive":
            c.execute("UPDATE experiments SET archived=1-archived,updated=? WHERE id=?", (now(), uid))
        elif action == "delete":
            if not c.execute(
                "DELETE FROM experiments WHERE id=? AND status NOT IN ('running','queued')", (uid,)
            ).rowcount:
                raise ValueError("Cancel job first")
            return {"deleted": uid}
        else:
            raise ValueError("Unsupported action")
    if action == "run":
        _pool.submit(_process, uid)
    return get(uid)
