"""MyoBench v1 request bodies shared by service adapters."""

from typing import Annotated, Literal

from pydantic import Field, JsonValue, model_validator
from typing_extensions import Self

from .schema import ID, Method, Strict, Text

Level = Annotated[float, Field(ge=0.8, le=0.999)]
Columns = Annotated[list[Text], Field(min_length=1, max_length=32)]
Reports = Annotated[list[ID], Field(min_length=1, max_length=24)]


ColumnRole = Literal["metric", "denominator", "lower", "upper", "group", "year", "unit"]
MappingPreset = Literal["custom", "estimate_ci", "counts", "longitudinal"]


class ImportRequest(Strict):
    """Apply a column mapping to a staged file without altering the original."""

    token: ID
    name: Text
    source: Text
    license: Text
    category: Text = "General"
    version: Text = "1.0"
    mapping: dict[Text, Text] = Field(default_factory=dict)
    units: dict[Text, Text] = Field(default_factory=dict)
    types: dict[Text, Literal["number", "text"]] = Field(default_factory=dict)
    metadata: dict[Text, Text] = Field(default_factory=dict)
    parent_id: ID | None = None
    preset: MappingPreset = Field(
        default="custom", description="Starting layout for role assignment. Only explicit roles apply."
    )
    roles: dict[ColumnRole, Text] = Field(
        default_factory=dict,
        description="Role to final column name after renaming. Each role needs its own column.",
        examples=[{"metric": "estimate", "lower": "low", "upper": "high", "unit": "scale"}],
    )

    @model_validator(mode="after")
    def separate_roles(self) -> Self:
        """Do not let one value stand in for multiple measurements."""
        if len(set(self.roles.values())) != len(self.roles):
            raise ValueError("Assign each role to a distinct column after renaming")
        return self


class StatsRequest(Strict):
    """Analyze existing table columns. Validate test-specific assumptions separately."""

    dataset_id: ID
    columns: Columns
    method: Text = "auto"
    level: Level = 0.95
    missing: Literal["omit", "raise"] = "omit"
    group: Text | None = None
    seed: int = Field(default=42, ge=0, le=2**32 - 1)
    correction: Literal["bonferroni", "holm", "fdr_bh"] = "holm"
    independent: bool = False


class ModelAuditRequest(Strict):
    """Existing published pairs on one scale. One table, evaluation series and endpoint."""

    dataset_id: ID
    observed: Text
    predicted: Text
    unit: Text
    endpoint: Text
    locator: Text
    confirmed: bool = False


class AuditRequest(Strict):
    """Audit published component rows against one recorded total."""

    dataset_id: ID
    unit: Text | None = None


class ReproduceRequest(Strict):
    """Recalculate one aggregate report using an explicit interval method."""

    report_id: ID
    assume_normal: bool = False
    method: Method = "wilson"
    level: Level = 0.95


class CompareRequest(Strict):
    """Check compatibility before comparing reports."""

    report_ids: Reports
    method: Method = "wilson"
    level: Level = 0.95

    @model_validator(mode="after")
    def unique(self) -> Self:
        """Prevent the same extract from being counted twice."""
        if len(set(self.report_ids)) != len(self.report_ids):
            raise ValueError("Repeated report ID")
        return self


class ParetoRequest(Strict):
    """Allow only reporting-quality criteria and skip incomplete points."""

    report_ids: Reports
    dimensions: Columns = Field(default_factory=lambda: ["completeness", "uncertainty_coverage"])
    directions: dict[Text, Literal["min", "max"]] = Field(default_factory=dict)
    tolerance: float = Field(default=0.0, ge=0.0)

    @model_validator(mode="after")
    def criteria(self) -> Self:
        """Exclude biological measurements from the objective set."""
        allowed = {
            "completeness",
            "uncertainty_coverage",
            "reproducibility",
            "source_completeness",
            "evidence_coverage",
            "latency_ms",
            "throughput",
            "peak_mb",
            "publications",
            "records",
            "largest_share",
            "rounding_mae_pp",
            "brier",
            "ece",
        }
        if not set(self.dimensions) <= allowed or not set(self.directions) <= set(self.dimensions):
            raise ValueError("Unsupported objective or direction")
        if len(set(self.dimensions)) != len(self.dimensions) or len(set(self.report_ids)) != len(
            self.report_ids
        ):
            raise ValueError("Repeated dimension or report")
        return self


class ExperimentRequest(Strict):
    """Save one reusable analysis configuration. Validate params against ACTIONS."""

    name: Text
    kind: Literal[
        "summary",
        "confidence",
        "correlation",
        "test",
        "audit",
        "model_audit",
        "reproduce",
        "compare",
        "pareto",
    ]
    params: dict[str, JsonValue]
    description: str = Field(default="", max_length=2000)
    project: Text = "Default"

    @model_validator(mode="after")
    def check_parameters(self) -> Self:
        """Reject unknown fields and unsupported actions before persistence."""
        ACTIONS[self.kind].model_validate(self.params)
        return self


class RenameRequest(Strict):
    """Change the visible name, preserving calculation metadata."""

    name: Text


class SettingsRequest(Strict):
    """Local defaults independent of existing saved analyses."""

    theme: Literal["system", "light", "dark"] = "system"
    level: Level = 0.95
    precision: int = Field(default=3, ge=0, le=10)
    unit: Text = "nm"
    workers: int = Field(default=2, ge=1, le=8)
    memory_mb: int = Field(default=1024, ge=128, le=16384)


class ExportRequest(Strict):
    """Render an immutable saved result."""

    experiment_id: ID
    format: Literal["pdf", "html", "json", "csv", "md"] = "pdf"


ACTIONS: dict[str, type[Strict]] = {
    "summary": StatsRequest,
    "confidence": StatsRequest,
    "correlation": StatsRequest,
    "test": StatsRequest,
    "audit": AuditRequest,
    "model_audit": ModelAuditRequest,
    "reproduce": ReproduceRequest,
    "compare": CompareRequest,
    "pareto": ParetoRequest,
}


class Composition(Strict):
    """Combine selected saved analyses without pooling their observations."""

    name: Text
    experiment_ids: list[ID] = Field(min_length=1, max_length=8)
    format: Literal["pdf", "html"] = "pdf"
    charts: bool = True
    tables: bool = True
    software: bool = True
