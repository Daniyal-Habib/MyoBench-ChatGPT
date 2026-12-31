"""Administrative delivery safeguards, using empty snapshots and synthetic metadata."""

import asyncio
import json
import os
import sqlite3
import sys

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from sqlalchemy import URL, create_engine
from typer.testing import CliRunner

from myobench import storage
from myobench.api import app, audit_app
from myobench.catalog import ROOT, digest, dump
from myobench.cli import app as cli
from myobench.delivery_records import EMPTY_SIGNOFF, PENDING, inspect_packet
from myobench.mcp_server import audit_mcp, mcp
from myobench.service import call

BASE = "/api/v1/delivery"
PACKET = BASE + "/handoffs/handoff-test"
DECISION = {"decision": "changes_requested", "scientist": "Dr Taylor", "note": "Check attribution"}
PRIVATE = "Private label"
RUN = CliRunner()


@pytest.fixture(autouse=True)
def isolate(monkeypatch, tmp_path):
    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))


@pytest.fixture
def http():
    with TestClient(app, base_url="http://127.0.0.1") as client:
        yield client


def store_snapshot(conn, *, reviewed=False):
    created = storage.now()
    conn.execute(
        "INSERT INTO delivery_campaigns VALUES(?,?,?,?,?,?,?,?)",
        ("local", PRIVATE, "DYSF", "LNP", "Archive record", None, "{}", created),
    )
    snapshot = {
        "id": "handoff-test",
        "campaign_id": "local",
        "campaign_name": PRIVATE,
        "created": created,
        "gene": "DYSF",
        "modality": "LNP",
        "payload": "Archive record",
        "requested_by": "Archive",
        "status": PENDING,
        "scientist_signoff": EMPTY_SIGNOFF,
        "disclaimer": "Test record",
        "candidates": [],
        "assays": [],
        "suggested_assay_panel": [],
        "review_checklist": [],
    }
    snapshot["content_sha256"] = digest(snapshot)
    conn.execute(
        """INSERT INTO delivery_handoffs(id,campaign_id,created,status,payload,review)
        VALUES(?,?,?,?,?,?)""",
        (
            "handoff-test",
            "local",
            created,
            DECISION["decision"] if reviewed else PENDING,
            dump(snapshot),
            dump(DECISION | {"decided": created}) if reviewed else None,
        ),
    )
    return snapshot


@pytest.fixture
def packet():
    storage.init()
    with storage.db() as conn:
        return store_snapshot(conn)


def test_legacy_review_survives_upgrade_without_retroactive_attestation(tmp_path):
    cfg = Config()
    cfg.set_main_option("script_location", str(ROOT / "migrations").replace("%", "%%"))
    engine = create_engine(URL.create("sqlite", database=str(tmp_path / "experiments.sqlite3")))
    with engine.begin() as conn:
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "0002")
    engine.dispose()
    with storage.db() as conn:
        conn.execute("INSERT INTO genes VALUES('DYSF','fixture','fixture')")
        snapshot = store_snapshot(conn, reviewed=True)
        # Upgrade a mixed workspace so a legacy marker accidentally applied to
        # every row cannot make a pending decision impossible to record.
        for uid in ("handoff-pending", "handoff-damaged"):
            item = snapshot | {"id": uid}
            del item["content_sha256"]
            item["content_sha256"] = digest(item)
            if uid == "handoff-damaged":
                item["campaign_name"] = "Changed after checksum"
            conn.execute(
                "INSERT INTO delivery_handoffs VALUES(?,?,?,?,?,NULL)",
                (uid, "local", item["created"], PENDING, dump(item)),
            )
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0002"
        old_payloads = dict(conn.execute("SELECT id,payload FROM delivery_handoffs"))

    summary = call("delivery_audit")
    assert summary["legacy_reviews"] == 1 and summary["reviewed"] == 0
    assert summary["packets"] == 3 and summary["pending"] == summary["integrity_failures"] == 1
    with storage.db() as conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0003"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert dict(conn.execute("SELECT id,payload FROM delivery_handoffs")) == old_payloads
        row = conn.execute("SELECT * FROM delivery_handoffs WHERE id=?", (snapshot["id"],)).fetchone()
        result = inspect_packet(row)
        assert result["legacy_review"] and result["review_sha256"] is None
        assert result["content_sha256"] == snapshot["content_sha256"]
        assert result["scientist_signoff"]["scientist"] == DECISION["scientist"]
        for sql in (
            "UPDATE delivery_handoffs SET review=NULL",
            "UPDATE delivery_handoffs SET payload='{}'",
            "DELETE FROM delivery_handoffs",
            "INSERT OR REPLACE INTO delivery_handoffs SELECT * FROM delivery_handoffs",
        ):
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(sql)


def test_audit_contract_and_cli(http, packet):
    spec = http.get(BASE + "/audit/openapi.json").json()
    assert set(spec["paths"]) == {BASE + "/audit", BASE + "/ai-brief"}
    assert all(list(item) == ["get"] for item in spec["paths"].values())
    assert "HandoffReviewRequest" not in json.dumps(spec)
    initial = http.get(BASE + "/audit").json()
    assert initial["pending"] == initial["packets"] == 1
    result = RUN.invoke(cli, ["--json", "delivery", "audit"])
    assert json.loads(result.stdout) == initial
    assert PRIVATE not in result.stdout and DECISION["scientist"] not in result.stdout
    assert all(type(x) is int for x in initial.values())


def test_restricted_http_has_no_write_or_record_routes(http, packet):
    with TestClient(audit_app, base_url="http://127.0.0.1") as client:
        for route in ("/ai-brief", "/audit", "/audit/openapi.json"):
            response = client.get(BASE + route)
            assert response.status_code == 200
            assert response.json() == http.get(BASE + route).json()
        for path in ("/", "/docs", "/openapi.json", PACKET, BASE + "/campaigns"):
            assert client.get(path).status_code == 404
        assert client.post(PACKET + "/review", json=DECISION).status_code == 404
        assert client.post(BASE + "/audit", json={}).status_code == 405
        assert client.get(BASE + "/audit", headers={"origin": "https://example.org"}).status_code == 403
    assert call("delivery_audit")["pending"] == 1


def test_restricted_mcp_and_no_delegated_review(packet):
    async def check():
        args = ["mcp", "--audit-only"]
        config = StdioServerParameters(
            command=sys.executable,
            args=["-m", "myobench.cli", *args],
            env=dict(os.environ),
        )
        async with stdio_client(config) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                expected = await audit_mcp.list_tools()
                assert {t.name: t.inputSchema for t in tools} == {
                    t.name: t.inputSchema for t in expected
                }
                audit_reads = {"get_delivery_ai_brief", "get_delivery_audit"}
                for tool in tools:
                    if tool.name in audit_reads:
                        assert tool.inputSchema == {
                            "title": tool.name + "Arguments",
                            "type": "object",
                            "properties": {},
                        }
                reads = {tool.name for tool in tools if tool.annotations.readOnlyHint}
                writes = {tool.name for tool in tools} - reads
                response = await session.call_tool("get_delivery_ai_brief", arguments={})
                assert not response.isError
                brief = json.loads(response.content[0].text)
                assert brief["access"] == "audit_only"
                assert brief["provider_integration"]["mcp_stdio_command"] == "myobench " + " ".join(args)
                assert not writes and reads == audit_reads
                assert set(brief["allowed_actions"]) == audit_reads
                hidden = await session.call_tool("list_delivery_campaigns", arguments={})
                assert hidden.isError
                result = await session.call_tool("get_delivery_audit", arguments={})
                assert json.loads(result.content[0].text) == call("delivery_audit")
                assert PRIVATE not in result.content[0].text
                denied = await session.call_tool(
                    "review_bench_handoff",
                    arguments={
                        "handoff_id": packet["id"],
                        **DECISION,
                        "decision": "approved_for_wet_lab",
                    },
                )
                assert denied.isError
        assert all(tool.annotations.readOnlyHint for tool in await mcp.list_tools())

    asyncio.run(check())
    assert call("delivery_audit")["pending"] == 1
