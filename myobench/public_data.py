"""Offline citation coverage for the frozen bibliographic projection of LNPDB."""

import json
from collections import defaultdict
from typing import Annotated

from pydantic import Field, StringConstraints, TypeAdapter

from .catalog import PUBLIC_ID, digest, verified
from .schema import Strict
from .statistics import pareto


class Publication(Strict):
    pmid: Annotated[str, StringConstraints(pattern="^[1-9][0-9]{0,8}$")]
    year: Annotated[int, Field(ge=1800, le=2026)] | None
    records: Annotated[int, Field(gt=0)]


def publication_data() -> tuple[dict, list[dict]]:
    """Check coverage mass and uniqueness before any bibliographic analysis."""
    source = json.loads(verified("lnpdb-publications.json"))
    rows = TypeAdapter(list[Publication]).validate_python(source.pop("rows"))
    if (
        not rows
        or len({x.pmid for x in rows}) != len(rows)
        or source["unattributed"] < 0
        or sum(r.records for r in rows) + source["unattributed"] != source["records"]
    ):
        raise ValueError("Inconsistent citation projection")
    return source, [r.model_dump() for r in rows]


def coverage() -> dict:
    """Leave one paper out of each year. Ranges describe sensitivity, not sampling error."""
    source, rows = publication_data()
    years: dict[int, list[int]] = defaultdict(list)
    missing = 0
    for row in rows:
        if row["year"] is None:
            missing += row["records"]
        else:
            years[row["year"]].append(row["records"])
    cards = []
    for year, counts in sorted(years.items()):
        total = sum(counts)
        cards.append(
            dict(
                id=str(year),
                publications=len(counts),
                records=total,
                largest_share=max(counts) / total,
                remaining_min=total - max(counts) if len(counts) > 1 else None,
                remaining_max=total - min(counts) if len(counts) > 1 else None,
            )
        )
    return dict(
        id=PUBLIC_ID,
        source=source,
        sha256=digest(dict(**source, rows=rows)),
        cards=cards,
        papers=len(rows),
        attributed=source["records"] - source["unattributed"],
        undated_records=missing,
        dated_records=sum(c["records"] for c in cards),
        method="Group by verified publication year. Largest share = largest paper count / annual records. Remaining range removes one paper at a time from years with at least two papers.",
        warnings=[
            "General publication metadata. Disease specificity and independence of records are unknown. No efficacy analysis.",
            "Records without PMID or year are excluded from annual totals. Missing ranges indicate a single paper. Leave-one-out ranges are sensitivity checks, not confidence intervals.",
        ],
    )


def annual_frontier(dimensions: list[str], directions: dict, tolerance: float) -> dict:
    data = coverage()
    if not set(dimensions) <= {"publications", "records", "largest_share"}:
        raise ValueError("Only bibliographic coverage dimensions are available for LNPDB")
    return dict(**data, **pareto(data["cards"], dimensions, directions, tolerance))
