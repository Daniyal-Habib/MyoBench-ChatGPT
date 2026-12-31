"""Regenerate the machine-readable offline contracts from the installed package."""

import json
from pathlib import Path
from myobench.schema import Gene, Report, ClinicalReport
from myobench.contracts import ExperimentRequest, ImportRequest, ModelAuditRequest
from myobench.api import app, audit_app

root = Path(__file__).resolve().parents[1]


def save(path: Path, value: dict) -> None:
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    for model in (Gene, Report, ClinicalReport, ExperimentRequest, ImportRequest, ModelAuditRequest):
        save(root / "data/schemas" / (model.__name__ + ".json"), model.model_json_schema())
    save(root / "docs" / "openapi.json", app.openapi())
    save(root / "docs" / "delivery-audit.openapi.json", audit_app.openapi())
