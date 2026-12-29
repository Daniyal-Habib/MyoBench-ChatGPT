"""Offline REST, CLI, MCP and report round trips against the real local service."""

import asyncio
import csv
import io
import json
import os
import sys
import time

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from myobench.api import app
from myobench.cli import app as cli
from myobench.exports import csv_line

BASE = "http://127.0.0.1:8000"
V = "/api/v1"


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("MYOBENCH_HOME", str(tmp_path))


@pytest.fixture
def http():
    with TestClient(app, base_url=BASE) as client:
        yield client


def test_security(http):
    assert http.get(V + "/genes", headers={"Host": "example.com"}).status_code == 400
    assert (
        http.post(V + "/experiments", json={}, headers={"Origin": "https://elsewhere.local"}).status_code
        == 403
    )
    r = http.post(V + "/benchmarks/reproduce", json={"report_id": "../no"})
    assert r.status_code == 422 and r.json()["request_id"] == r.headers["x-request-id"]
    assert http.get("/docs").status_code == 200
    assert "/api/v1/benchmarks/pareto" in http.get("/openapi.json").json()["paths"]


def test_core(http):
    assert http.get(V + "/health").json()["status"] == "ok"
    assert http.get(V + "/genes/SGCB").json()["symbol"] == "SGCB"
    assert http.get(V + "/studies/sgcb-r4").json()["modality"] == "AAV"
    r = http.post(V + "/benchmarks/compare", json={"report_ids": ["sgcb-r4", "marina"]})
    assert r.json()["checks"][0]["blocked_by"]
    assert http.post(V + "/benchmarks/pareto", json={"report_ids": ["sgcb-r4", "marina"]}).json()[
        "frontier"
    ]


def test_import(http):
    file = b"category,x\n=SUM(B1),2\ncontrol,4\n"
    p = http.post(V + "/datasets/preview", files={"file": ("a.csv", file, "text/csv")})
    assert p.status_code == 200, p.text
    meta = {
        "token": p.json()["token"],
        "name": "software test",
        "source": "Non-biological test fixture",
        "license": "MIT",
    }
    r = http.post(V + "/datasets/import", json=meta)
    assert r.status_code == 201, r.text
    key = r.json()["id"]
    path = f"{V}/datasets/{key}"
    assert http.get(path + "/quality").json()["row_count"] == 2
    assert http.get(path + "/rows?limit=1").json()["total"] == 2
    assert http.get(path + "/export?format=json").json()[0]["category"] == "=SUM(B1)"
    assert "'=SUM(B1)" in http.get(path + "/export").text
    r = http.post(V + "/statistics/summary", json=dict(dataset_id=key, columns=["x"]))
    assert r.json()["columns"]["x"]["mean"] == 3
    assert next(csv.reader(io.StringIO(csv_line([-1, " @foo", "+3", "\n=2"])))) == [
        "-1",
        "' @foo",
        "'+3",
        "'\n=2",
    ]


def test_job_and_downloads(http):
    path = V + "/experiments"
    spec = dict(name="<script>alert(1)</script>", kind="reproduce", params=dict(report_id="sgcb-r4"))
    r = http.post(path, json=spec)
    assert r.status_code == 201, r.text
    key = r.json()["id"]
    assert http.get(f"{V}/reports/{key}").status_code == 422
    assert http.post(f"{path}/{key}/run").status_code == 202
    for _ in range(100):
        job = http.get(f"{V}/jobs/{key}").json()
        if job["status"] in ["failed", "completed"]:
            break
        time.sleep(0.05)
    assert job["status"] == "completed", job
    assert job["result"]["rows"][0]["reproduced"] == pytest.approx(100 * 5 / 6)
    stream = http.get(f"{V}/jobs/{key}/events").text
    assert "event: done" in stream and "completed" in stream
    for fmt in ("html", "csv", "md", "json", "pdf"):
        r = http.get(f"{V}/reports/{key}?format={fmt}")
        assert r.status_code == 200, r.content[:300]
        assert (
            http.post(V + "/reports/generate", json={"experiment_id": key, "format": fmt}).content
            == r.content
        )
        if fmt == "pdf":
            assert r.content.startswith(b"%PDF-")
        if fmt == "json":
            assert r.json() == job
        if fmt in ("md", "html"):
            assert "<script>" not in r.text
    assert http.post(f"{path}/{key}/duplicate").json()["id"] != key
    assert http.post(f"{path}/{key}/rename", json={"name": "Renamed"}).json()["name"] == "Renamed"
    assert http.post(f"{path}/{key}/archive").json()["archived"]
    assert http.delete(f"{path}/{key}").status_code == 200


def test_cli(tmp_path):
    runner = CliRunner()

    def run(*args):
        out = runner.invoke(cli, ["--json", *args])
        assert out.exit_code == 0, (out.exception, out.output)
        return json.loads(out.stdout)

    assert run("genes", "show", "SGCB")["symbol"] == "SGCB"
    key = run("experiments", "create", "test", "reproduce", '{"report_id":"marina"}')["id"]
    assert run("experiments", "run", key)["status"] == "completed"
    file = tmp_path / "report.json"
    run("reports", "export", key, "--format", "json", "--output", str(file))
    assert run("experiments", "import", str(file))["status"] == "draft"
    assert runner.invoke(cli, ["--json", "genes", "show", "bad"]).exit_code != 0


def test_mcp_stdio():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def verify():
        config = StdioServerParameters(
            command=sys.executable, args=["-m", "myobench.mcp_server"], env=dict(os.environ)
        )
        async with stdio_client(config) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                assert len(tools) == 19 and all(x.annotations.readOnlyHint for x in tools)
                res = await session.call_tool("reproduce_benchmark", arguments={"report_id": "sgcb-r4"})
                assert not res.isError and "reproduced" in res.content[0].text
                coverage = await session.call_tool(
                    "publication_coverage", arguments={"objective": "records"}
                )
                assert not coverage.isError and "undated_records" in coverage.content[0].text
                err = await session.call_tool("reproduce_benchmark", arguments={"report_id": "../x"})
                assert err.isError

    asyncio.run(verify())


def test_multipage_report(http):
    from myobench.exports import render

    report = http.post(
        V + "/benchmarks/compare", json={"report_ids": ["sgcb-r4", "marina", "kenjo"]}
    ).json()
    experiment = dict(
        id="test", name="Multipage test", kind="compare", params={}, status="completed", result=report
    )
    html = render(experiment, "html").decode()
    assert "pmid" in html and "Assumptions" in html and "Comparability" in html
    pdf = render(experiment, "pdf")
    assert pdf.count(b"/Type /Page") > 3 and pdf == render(experiment, "pdf")
    experiment.update(
        kind="confidence",
        result={
            "intervals": [
                {"row": n, "label": "Software fixture", "lower": None, "upper": None} for n in range(601)
            ]
        },
    )
    assert b"First 500" not in render(experiment, "html")
    assert render(experiment, "pdf").count(b"/Type /Page") > 8
    assert len(json.loads(render(experiment, "json"))["result"]["intervals"]) == 601


def test_print_bundle(http):
    e = http.post(
        V + "/experiments",
        json=dict(name="Reference", kind="reproduce", params={"report_id": "sgcb-r4"}),
    ).json()
    body = dict(name="Collection", experiment_ids=[e["id"]], format="html", software=False)
    assert http.post(V + "/reports/compose", json=body).status_code == 422
    http.post(V + "/experiments/" + e["id"] + "/run")
    http.get(V + "/jobs/" + e["id"] + "/events")
    html = http.post(V + "/reports/compose", json=body)
    assert (
        "<meter" in html.text and "Collection" in html.text and "Software dependencies" not in html.text
    )
    pdf = http.post(V + "/reports/compose", json=body | {"format": "pdf", "tables": False})
    assert pdf.content.startswith(b"%PDF")
