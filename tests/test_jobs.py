import time

import pytest

from myobench import storage
from myobench.service import call


@pytest.fixture(autouse=True)
def local(tmp_path, monkeypatch):
    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))


def wait(a):
    for _ in range(100):
        x = call("experiment", experiment_id=a["id"])
        if x["status"] not in ("queued", "running"):
            return x
        time.sleep(0.03)
    raise AssertionError("Timeout")


def test_job():
    x = call("create", name="reproduction", kind="reproduce", params={"report_id": "sgcb-r4"})
    r = wait(call("run", experiment_id=x["id"]))
    assert r["status"] == "completed", r["error"]
    storage._initialize.cache_clear()
    assert call("experiment", experiment_id=x["id"]) == r
    rerun = wait(call("run", experiment_id=x["id"]))
    assert rerun["id"] != r["id"] and rerun["output_hash"] == r["output_hash"]
    assert len(call("events", experiment_id=r["id"])) == 5
    assert call("rename", experiment_id=r["id"], name="new")["name"] == "new"
    assert call("archive", experiment_id=r["id"])["archived"]
    assert call("delete", experiment_id=r["id"])["deleted"] == r["id"]


def test_registry():
    assert call("gene", symbol="SGCB")["transcripts"][0]["length_nt"] == 4248
    assert call("compare", report_ids=["sgcb-r4", "marina"])["checks"][0]["blocked_by"]
    assert "kenjo" not in call("pareto", report_ids=["sgcb-r4", "kenjo"])["frontier"]


def test_backup(tmp_path, monkeypatch):
    from myobench.maintenance import backup, restore

    src = tmp_path / "workspace"
    monkeypatch.setenv("MYOBENCH_HOME", str(src))
    a = call("create", name="Stored", kind="reproduce", params={"report_id": "sgcb-r4"})
    dest = tmp_path / "backup"
    clone = tmp_path / "copy"
    backup(dest)
    restore(dest, clone)
    monkeypatch.setenv("MYOBENCH_HOME", str(clone))
    assert call("experiment", experiment_id=a["id"]) == a
    with pytest.raises(ValueError):
        restore(dest, src)
    (dest / "experiments.sqlite3").write_bytes(b"broken")
    with pytest.raises(ValueError):
        restore(dest, tmp_path / "bad")


def test_batch():
    specs = [
        dict(name="Reference check", kind="audit", params={"dataset_id": "length-" + k})
        for k in ("sgcb", "dmd")
    ]
    queued = call("batch", experiments=specs)
    assert all(wait(x)["result"]["difference"] == 0 for x in queued)


def test_migration_and_cancellation(monkeypatch):
    import threading
    from myobench import service

    entered, release = threading.Event(), threading.Event()
    original = service.reproduce

    def wait_for_cancel(*args, **kwargs):
        entered.set()
        assert release.wait(timeout=6)
        return original(*args, **kwargs)

    monkeypatch.setattr(service, "reproduce", wait_for_cancel)
    draft = call("create", kind="reproduce", params={"report_id": "sgcb-r4"}, name="Cancellation")
    with storage.db() as conn:
        assert conn.execute("select version_num from alembic_version").fetchone()[0] == "0001"
        assert conn.execute("pragma foreign_key_check").fetchall() == []
    uid = draft["id"]
    call("run", experiment_id=uid)
    try:
        assert entered.wait(timeout=5)
        assert call("cancel", experiment_id=uid)["status"] == "cancelled"
    finally:
        release.set()
    from myobench import jobs

    with jobs._gate:
        assert jobs._gate.wait_for(lambda: jobs._active == 0, timeout=5)
    assert call("experiment", experiment_id=uid)["result"] is None
