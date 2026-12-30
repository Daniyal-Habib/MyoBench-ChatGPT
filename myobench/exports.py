"""Deterministic reports from frozen results. No service calls or network requests."""

import csv
import html
import io
import re
from collections.abc import Iterable, Iterator
from pathlib import Path
from threading import Lock
from typing import Any

from . import __version__
from .catalog import dump, digest
from .contracts import Composition

MIME = {
    "pdf": "application/pdf",
    "md": "text/markdown",
    "html": "text/html",
    "csv": "text/csv",
    "json": "application/json",
}
Section = tuple[str, list[str], list[list[Any]]]
_LIMIT = "Retrospective arithmetic on selected records. No causal, safety or therapeutic inference. Missing data are unavailable, never zero. JSON retains the complete computation and full precision."
_pdf_lock = Lock()


def csv_line(values: Iterable[Any]) -> str:
    """Neutralize spreadsheet expressions, retaining real numeric types."""
    out = io.StringIO(newline="")

    def cell(v: Any) -> Any:
        if isinstance(v, str) and (
            v.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠"))
            or v.startswith(("\t", "\n", "\r"))
        ):
            return "'" + v
        return v

    csv.writer(out).writerow(map(cell, values))
    return out.getvalue()


def render_quality(audit: dict, format: str) -> bytes:
    """Export an immutable dataset's quality profile without exporting observation rows."""
    if format == "json":
        return dump(audit).encode("utf-8")
    if format != "csv":
        raise ValueError("Quality export requires csv or json")
    common = (
        "dataset_id",
        "name",
        "version",
        "sha256",
        "analytical_sha256",
        "source",
        "license",
        "classification",
        "verification",
        "preset",
        "row_count",
        "column_count",
        "duplicates",
        "completeness",
    )
    fields = ("count", "missing", "missing_percent", "unique", "constant", "outliers")
    lines = [csv_line([*common, "column", "role", "unit", "type", *fields, "missing_rows_first_50"])]
    roles = {column: role for role, column in audit["roles"].items()}
    for name, item in audit["columns"].items():
        lines.append(
            csv_line(
                [
                    *(audit[k] for k in common),
                    name,
                    roles.get(name),
                    audit["units"].get(name),
                    "number" if name in audit["numeric_columns"] else "text",
                    *(item.get(k) for k in fields),
                    dump(item.get("missing_rows", [])),
                ]
            )
        )
    return "".join(lines).encode("utf-8")


def _flat(value: Any, path: str = "") -> Iterator[tuple[str, Any]]:
    if isinstance(value, dict):
        for k, v in value.items():
            yield from _flat(v, path + "/" + str(k).replace("~", "~0").replace("/", "~1"))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _flat(v, path + "/" + str(i))
    else:
        yield path, value


def _show(value: Any) -> str:
    if value is None:
        return "Unavailable"
    if isinstance(value, float):
        return f"{value:.7g}"
    if isinstance(value, (list, dict)):
        return dump(value)
    return str(value)


def _fields(data: dict) -> list[list[Any]]:
    return [[str(k).replace("_", " "), v] for k, v in data.items() if not isinstance(v, (dict, list))]


def _limits(bounds: list | None, level: float | None) -> str | None:
    if bounds is None or level is None:
        return None
    return f"{level:.1%} ({_show(bounds[0])} to {_show(bounds[1])})"


def _sections(exp: dict) -> Iterator[Section]:
    if "_collection" in exp:
        for record in exp["_collection"]:
            yield record["name"], ["Analysis", "Result hash"], [[record["kind"], record["output_hash"]]]
            for title, head, rows in _sections(record):
                if not exp["software"] and title in {"Software dependencies", "Source hashes"}:
                    continue
                if not exp["tables"] and (
                    title in {"Pairs", "Components", "Cards", "Aggregate measurements (%)"}
                    or title.startswith("Clinical outcomes ·")
                    or title == "Source and interpretation"
                    or title.endswith(" distribution")
                ):
                    continue
                yield title, head, rows
        return
    result = exp["result"]
    columns = ["Field", "Recorded value"]
    params = dict(exp["params"])
    if result.get("kind") == "clinical":
        params.pop("method", None)
        if not result["summary"]["calculated_intervals"]:
            params.pop("level", None)
    yield (
        "Analysis record",
        columns,
        [[k, exp.get(k)] for k in ("description", "project", "kind", "id", "updated", "elapsed")]
        + [[k, v] for k, v in params.items()],
    )
    reports = result.get("reports", [result] if exp["kind"] == "reproduce" else [])
    for item in reports:
        source = item.get("source", {})
        if item.get("kind") == "clinical":
            yield (
                source["title"],
                columns,
                (
                    [
                        [k, source[k]]
                        for k in ("source", "version", "locator", "method", "cohort", "time", "license")
                    ]
                    + _fields(source["source_meta"])
                    + [["Method", item["formula"]]]
                ),
            )
            for statistic in dict.fromkeys(v["statistic"] for v in item["rows"]):
                clinical_rows = [v for v in item["rows"] if v["statistic"] == statistic]
                header = ["Endpoint (unit)", "Group and visit", "n", statistic]
                fields = []
                for key, name in [
                    ("sd", "Printed SD"),
                    ("reported_ci", "Published CI"),
                    ("reported_width", "CI width"),
                    ("calculated_ci", "Calculated t CI"),
                ]:
                    if any(v[key] is not None for v in clinical_rows):
                        fields.append(key)
                        header.append(name)
                values = []
                for v in clinical_rows:
                    formatted = v | {
                        "reported_ci": _limits(v["reported_ci"], v["level"]),
                        "calculated_ci": _limits(v["calculated_ci"], v["calculated_level"]),
                    }
                    values.append(
                        [
                            v["label"] + " (" + v["unit"] + ")",
                            v["group"] + " · " + v["visit"],
                            v["n"],
                            v["estimate"],
                            *[formatted[key] for key in fields],
                        ]
                    )
                yield "Clinical outcomes · " + statistic, header, values
            yield (
                "Endpoint definitions",
                ["Endpoint", "Measure", "Source location"],
                [
                    list(entry)
                    for entry in dict.fromkeys(
                        (x["label"], x["measure"], x["locator"]) for x in item["rows"]
                    )
                ],
            )
            yield (
                "Source and interpretation",
                ["Notes"],
                [[msg] for msg in dict.fromkeys(w for r in item["rows"] for w in r["warnings"])],
            )
            yield "Coverage", columns, _fields(item["summary"])
            yield "Interpretation", ["Limitations"], [[w] for w in item["warnings"]]
            continue
        yield (
            source.get("title", item["id"]),
            columns,
            [
                [k, source.get(k)]
                for k in ("source", "version", "locator", "method", "cohort", "time", "license")
            ]
            + _fields(source.get("source_meta", {}))
            + [
                ["Method", item.get("formula")],
                ["Calculated interval", f"{item['method']} at {item['level']:.1%}"],
            ],
        )
        yield (
            "Aggregate measurements (%)",
            ["Endpoint", "Count / n", "Reported", "Calculated", "Interval (%)", "Gap (pp)"],
            [
                [
                    x["label"],
                    f"{x['events'] if x['events'] is not None else '–'} / {x['n'] or '–'}",
                    x["reported"],
                    x["reproduced"],
                    " to ".join(map(_show, x["ci"])) if x["ci"] else None,
                    x["delta"],
                ]
                for x in item["rows"]
            ],
        )
        if any(x.get("reported_ci") is not None for x in item["rows"]):
            yield (
                "Reported intervals (%)",
                ["Endpoint", "Method", "Level", "Lower", "Upper", "Match"],
                [
                    [
                        x["label"],
                        x["reported_method"],
                        x["reported_level"],
                        *x["reported_ci"],
                        x["interval_match"],
                    ]
                    for x in item["rows"]
                    if x.get("reported_ci") is not None
                ],
            )
        yield "Verification", columns, _fields(item["summary"])
        if item.get("metric_checks"):
            yield (
                "Reproduction of published metrics",
                ["Metric", "Reported", "Reproduced", "Tolerance", "Status"],
                [
                    [k, v["reported"], v["reproduced"], v["tolerance"], v["status"]]
                    for k, v in item["metric_checks"].items()
                ],
            )
        if item.get("model"):
            yield (
                "Published model audit",
                columns,
                [[k, v] for k, v in _flat(item["model"]) if not k.startswith("/curve/")],
            )
        yield (
            "Interpretation",
            ["Assumptions and warnings"],
            [[x] for x in source.get("assumptions", []) + item.get("warnings", [])],
        )
    if result.get("checks"):
        yield (
            "Comparability",
            ["First", "Second", "Restrictions", "Assessment"],
            [
                [r["left"], r["right"], ", ".join(r["blocked_by"]), r["interpretation"]]
                for r in result["checks"]
            ],
        )
        for pair in result["checks"]:
            if pair["tests"]:
                yield (
                    f"{pair['left']} versus {pair['right']}",
                    columns,
                    [[k, v] for k, v in _flat(pair["tests"])],
                )
    if not reports:
        yield "Results", columns, _fields(result)
        if exp["kind"] == "model_audit" and result["leave_one_out_aafe"]:
            yield (
                "Sensitivity",
                ["AAFE after omitting one pair", "Value"],
                [
                    [name, value]
                    for name, value in zip(("Minimum", "Maximum"), result["leave_one_out_aafe"])
                ],
            )
        for key in ("intervals", "pairs", "components", "cards"):
            if result.get(key):
                records = result[key]
                labels = list(dict.fromkeys(k for x in records for k in x))
                for i in range(1, len(labels), 5):
                    group = [labels[0], *labels[i : i + 5]]
                    yield key.title(), group, [[x.get(k) for k in group] for x in records]
        for col, v in result.get("columns", {}).items():
            yield col, columns, _fields(v)
            if v.get("histogram"):
                yield (
                    f"{col} distribution",
                    ["Lower", "Upper", "Count"],
                    [[x["lower"], x["upper"], x["count"]] for x in v["histogram"]],
                )
        notes = result.get("assumptions", []) + result.get("warnings", [])
        if notes:
            yield "Interpretation", ["Assumptions and warnings"], [[x] for x in notes]
        for k in (
            "frontier",
            "excluded",
            "dominated_by",
            "source",
            "limitations",
            "missing",
            "units",
            "effect",
        ):
            if isinstance(result.get(k), (dict, list)):
                yield k.title(), columns, [[a, v] for a, v in _flat(result[k])]
    yield "Scope", ["Limitations"], [[_LIMIT]]
    appendix = {
        k: v
        for k, v in exp.items()
        if k
        not in ("result", "params", "name", "description", "project", "kind", "id", "updated", "elapsed")
    }
    env = appendix.pop("environment", {})
    yield "Reproduction record", columns, [[k, v] for k, v in _flat(appendix)] + _fields(env)
    for section in ("packages", "files"):
        if env.get(section):
            yield (
                "Software dependencies" if section == "packages" else "Source hashes",
                ["Component", "Version or SHA-256"],
                [[k, v] for k, v in sorted(env[section].items())],
            )


def _markdown(exp: dict) -> bytes:
    def quote(value: Any) -> str:
        return re.sub(
            r"([\\|*_{}\[\]()`!#~])",
            r"\\\1",
            html.escape(_show(value).replace("\n", " ").replace("\r", " ")),
        )

    lines = ["# " + quote(exp["name"]), "", f"MyoBench {__version__} • Retrospective analysis"]
    for title, head, rows in _sections(exp):
        if rows:
            lines += [
                "",
                "## " + quote(title),
                "",
                " | ".join(map(quote, head)),
                " | ".join(["---"] * len(head)),
            ]
            lines += [" | ".join(map(quote, row)) for row in rows]
    return ("\n".join(lines) + "\n").encode()


def _html(exp: dict) -> bytes:
    def quote(value: Any) -> str:
        return html.escape(_show(value))

    parts = [
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>MyoBench</title><style>body{margin:auto;max-width:940px;padding:4%;color:#1a293c;font:14px/1.45 system-ui}small{color:#146451}h2{color:#146451;break-after:avoid}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{text-align:left;padding:7px;border-bottom:1px solid #ddd;overflow-wrap:anywhere}th{background:#edf4f2}tr{break-inside:avoid}meter{width:88px;margin-left:8px;accent-color:#146451}</style><body><small>MYOBENCH / '
        + __version__
        + " &nbsp; RETROSPECTIVE ANALYSIS</small><h1>"
        + quote(exp["name"])
        + "</h1>"
    ]
    for title, head, rows in _sections(exp):
        if not rows:
            continue
        parts.append(
            "<h2>"
            + quote(title)
            + "</h2><table><thead><tr>"
            + "".join("<th>" + quote(v) + "</th>" for v in head)
            + "</tr></thead><tbody>"
        )
        for row in rows:
            parts.append("<tr>")
            for col, value in zip(head, row):
                meter = (
                    f'<meter min="0" max="100" value="{float(value)}"></meter>'
                    if exp.get("charts", True)
                    and col == "Calculated"
                    and isinstance(value, (int, float))
                    else ""
                )
                parts.append("<td>" + quote(value) + meter + "</td>")
            parts.append("</tr>")
        parts.append("</tbody></table>")
    return ("".join(parts) + "</body></html>").encode()


def _pdf(exp: dict) -> bytes:
    import reportlab
    from reportlab.graphics.shapes import Drawing, Rect
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        CondPageBreak,
        LongTable,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        TableStyle,
    )

    for name, filename in [("MB", "Vera.ttf"), ("MBB", "VeraBd.ttf")]:
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(
                TTFont(name, str(Path(reportlab.__file__).parent / "fonts" / filename))
            )
    out = io.BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=A4,
        leftMargin=42,
        rightMargin=42,
        topMargin=62,
        bottomMargin=55,
        invariant=1,
        title="MyoBench report",
        author="MyoBench",
    )
    accent = "#17655c"

    def para(v: Any, size: int = 8, bold: bool = False) -> Paragraph:
        s = re.sub(r"[\x00-\x1f]", " ", _show(v))
        # The bundled Vera font lacks Greek alpha. Spell it out in print.
        s = s.replace("αDG", "alpha-DG").replace("α", "alpha")
        return Paragraph(
            html.escape(s[:900] + (" … [see JSON]" if len(s) > 900 else "")),
            ParagraphStyle(
                "row",
                fontName="MBB" if bold else "MB",
                fontSize=size,
                leading=size * 1.42,
                textColor=HexColor(accent if bold else "#203047"),
                keepWithNext=int(size > 11),
                spaceAfter=5 if size == 11 else 0,
            ),
        )

    def page(canvas: Any, doc: Any) -> None:
        canvas.setFillColor(HexColor(accent))
        canvas.setFont("MBB", 9)
        canvas.drawString(48, A4[1] - 38, "MYOBENCH    /    RETROSPECTIVE ANALYSIS")
        canvas.setFont("MB", 8)
        canvas.drawString(48, 30, f"MyoBench {__version__}    /    " + exp["id"])
        canvas.drawRightString(A4[0] - 48, 30, f"Page {doc.page}")

    story = [para(exp["name"], 16, True)]
    for title, head, rows in _sections(exp):
        if not rows:
            continue
        if len(rows) > 500:
            title += f" • First 500 of {len(rows)} rows. See CSV or JSON for all records."
            rows = rows[:500]
        story.extend((CondPageBreak(100), Spacer(1, 14), para(title, 11, True)))
        width = doc.width - 12
        widths = (
            [width]
            if len(head) == 1
            else [width * 0.31] + [width * 0.69 / (len(head) - 1)] * (len(head) - 1)
        )
        data = [[para(k, 8, True) for k in head]]
        for row in rows:
            cells = [para(v) for v in row]
            if (
                exp.get("charts", True)
                and title.startswith("Aggregate measurements")
                and isinstance(row[3], (int, float))
            ):
                w = widths[3] - 14
                graphic = Drawing(w, 7)
                graphic.add(Rect(0, 1, w, 3, strokeColor=None, fillColor=HexColor("#d5e6e1")))
                graphic.add(
                    Rect(0, 1, w * row[3] / 100, 3, strokeColor=None, fillColor=HexColor(accent))
                )
                cells[3] = [cells[3], graphic]
            data.append(cells)
        story.append(
            LongTable(
                data,
                colWidths=widths,
                repeatRows=1,
                splitInRow=1,
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#e4f1ee")),
                        ("LINEBELOW", (0, 0), (-1, -1), 0.35, HexColor("#d9e1e9")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                ),
            )
        )
    doc.build(story, onFirstPage=page, onLaterPages=page)
    return out.getvalue()


def render(experiment: dict, format: str) -> bytes:
    """Export a completed frozen result without rerunning or looking up live datasets."""
    if experiment.get("status") != "completed" or not isinstance(experiment.get("result"), dict):
        raise ValueError("Select a completed experiment")
    if format == "json":
        return (dump(experiment) + "\n").encode()
    if format == "csv":
        return (
            csv_line(["json_pointer", "value"]) + "".join(csv_line(pair) for pair in _flat(experiment))
        ).encode()
    if format == "html":
        return _html(experiment)
    if format == "md":
        return _markdown(experiment)
    if format == "pdf":
        with _pdf_lock:
            return _pdf(experiment)
    raise ValueError("Unsupported format")


def compose(items: list[dict], settings: Composition) -> bytes:
    """Print completed records with stable order, bibliography and separate warnings."""
    if len(set(settings.experiment_ids)) != len(items) or any(x["status"] != "completed" for x in items):
        raise ValueError("Select distinct completed experiments")
    if sum(len(dump(x)) for x in items) > 25_000_000:
        raise ValueError("Report too large. Export fewer records.")
    return render(
        dict(
            **settings.model_dump(),
            id=digest(settings.model_dump())[:24],
            status="completed",
            result={},
            _collection=items,
        ),
        settings.format,
    )
