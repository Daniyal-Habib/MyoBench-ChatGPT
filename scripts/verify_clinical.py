"""Check the v0.3 extracts against six fixed, versioned PMC article XML files.

Run explicitly with --download, or use --directory containing the files named
<PMC number>.xml (digits only). The web service never invokes this script.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import httpx
from defusedxml import ElementTree

ROOT = Path(__file__).resolve().parents[1]
ARTICLES = {
    "13255415": ("Tab1", "4f46ecd6205a0f0e6a2edd5fdaf7068d24d640ebaed3fbd2e8f403551064e9c6"),
    "4520221": ("T6", "03202eeb0cb20d57c5794d1f01630ae2ff106417aa80f8a2fee9eae53f886c59"),
    "4818744": ("acn3287-tbl-0003", "f02245e2ddb7f749bb9cecb142ca3a8c8dcc72be856032a674a22f1de565539e"),
    "9311426": ("mus27524-tbl-0003", "f8143b116a6ca7347052c44a452e8437cdf61dfd829d9ed8e6e0ee3b02fc89c5"),
    "11431404": (
        "genes-15-01144-t003",
        "b2aa076260b1d974df0e4a21f84dd7b9f54573d1bd665fd8f4cbd7c481ace571",
    ),
    "12386104": (
        "genes-16-00987-t002",
        "f5798db476cccefbd0a146e111bf16efbad19bf147106670e2fea8a0e7a40fab",
    ),
}
MAX_BYTES = 2_000_000


def read_article(pmc: str, directory: Path | None) -> bytes:
    """Never send local data or follow arbitrary addresses."""
    if pmc not in ARTICLES:
        raise ValueError("Unrecognized article")
    if directory:
        with (directory / f"{pmc}.xml").open("rb") as f:
            return f.read(MAX_BYTES + 1)
    path = f"PMC{pmc}.1"
    url = f"https://pmc-oa-opendata.s3.amazonaws.com/{path}/{path}.xml"
    body = bytearray()
    with httpx.stream("GET", url, timeout=30) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes():
            body.extend(chunk)
            if len(body) > MAX_BYTES:
                raise ValueError(f"Unexpected article size for {path}")
    return bytes(body)


def mean_sd(cell: str) -> tuple[float, float]:
    """Parse the mean (SD) and mean ± SD formats of the reviewed cells only."""
    number = r"(\d+(?:\.\d+)?)"
    match = re.fullmatch(number + r"\s*(?:\(|±\s*)" + number + r"\)?", cell)
    if match is None:
        raise ValueError(f"Unexpected mean and SD format in {cell!r}")
    return float(match[1]), float(match[2])


def verify(pmc: str, xml: bytes, reports: dict[str, Any]) -> int:
    table_id, checksum = ARTICLES[pmc]
    if hashlib.sha256(xml).hexdigest() != checksum:
        raise ValueError(f"PMC{pmc} source revision differs. Manual review required.")
    root = ElementTree.fromstring(xml)
    table = root.find(f".//table-wrap[@id='{table_id}']")
    if table is None:
        raise ValueError(f"Missing PMC{pmc} table")
    matrix = [[" ".join("".join(cell.itertext()).split()) for cell in row] for row in table.iter("tr")]
    pmid = root.findtext(".//article-id[@pub-id-type='pmid']")
    doi = root.findtext(".//article-id[@pub-id-type='doi']")
    license_urls = {
        attr.split("licenses/")[-1].strip("/").replace("/", "-").upper()
        for link in root.findall(".//license//ext-link")
        for attr in link.attrib.values()
        if "creativecommons.org/licenses/" in attr
    }

    def check(
        key: str, index: int, values: tuple[float, float | None], n: int | None, statistic: str = "mean"
    ) -> None:
        report = reports[key]
        row = report["rows"][index]
        meta = report["source_meta"]
        if (
            report["source"] != f"https://pmc.ncbi.nlm.nih.gov/articles/PMC{pmc}/"
            or meta["pmid"] != pmid
            or meta["doi"] != doi
            or (
                report["license"] != "Facts-only"
                if pmc == "4520221"
                else report["license"].removeprefix("CC-") not in license_urls
            )
            or row["statistic"] != statistic
            or (row["estimate"], row.get("sd"), row["n"]) != (*values, n)
        ):
            raise ValueError(f"Source or observation mismatch in {key} row {index + 1}")

    # Cell positions are meaningful only within the checked XML revisions.
    if pmc == "13255415":
        cells = list(table.iter("tr"))[6]
        for col, gene, subtype in [(3, "sgca", "R3"), (4, "sgcd", "R6")]:
            key = gene + "-ck"
            if subtype not in matrix[0][col] or reports[key]["rows"][0]["unit"] != "IU/L":
                raise ValueError("Incorrect CK group or unit")
            # The first paragraph is the mean. The second is the reported range.
            check(key, 0, (float(cells[col].findtext("p")), None), None)
        return 2
    if pmc == "4520221":
        for series in matrix[1:4]:
            key = series[0].lower() + "-phenotypes"
            for i, label in enumerate(("Typical Ullrich", "Intermediate", "Bethlem")):
                if reports[key]["rows"][i]["label"] != label:
                    raise ValueError("Phenotype row mismatch")
                check(key, i, (int(series[i + 2]), None), int(series[-1]), "count")
        return 9
    if pmc == "4818744":
        for i in range(2):
            check("capn3-spirometry", i, mean_sd(matrix[24 + i][1]), None)
        return 2
    if pmc == "9311426":
        row = matrix[11]
        for i in range(2):
            check("dysf-fvc", i, mean_sd(row[1 + i]), int(row[3]))
        return 2
    if pmc == "11431404":
        row = matrix[4]
        percent = float(row[-1].split()[-1].rstrip("%."))
        check("sgcg-fvc", 0, (percent, None), int(row[1].split()[0]))
        return 1
    for i in (1, 2, 4):
        gene = matrix[0][i].split()[0]
        check(gene.lower() + "-ck", 0, mean_sd(matrix[5][i]), None)
    return 3


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--directory", type=Path)
    options.add_argument("--download", action="store_true")
    args = parser.parse_args()
    reports = {x["id"]: x for x in json.loads((ROOT / "benchmarks/reports.json").read_bytes())}
    for pmc in ARTICLES:
        rows = verify(pmc, read_article(pmc, args.directory), reports)
        print(f"PMC{pmc}.1 verified {rows} source rows")


if __name__ == "__main__":
    main()
