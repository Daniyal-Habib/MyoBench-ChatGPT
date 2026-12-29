from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=350)]
ID = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9._-]{0,79}$")]
Count = Annotated[int, Field(ge=0, le=100_000_000)]
Prob = Annotated[float, Field(ge=0, le=1)]
Method = Literal["wilson", "exact"]
Metric = Literal[
    "mae",
    "rmse",
    "r2",
    "pearson",
    "spearman",
    "brier",
    "ece",
    "rounding_mae_pp",
    "completeness",
    "uncertainty_coverage",
    "reproducibility",
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Transcript(Strict):
    accession: Text
    length_nt: int
    refseq: Text | None
    translation_aa: int | None
    coding_length_nt: int | None
    source: Text


class Gene(Strict):
    name: Text
    aliases: list[str]
    location: Text
    ensembl_id: Text
    ncbi_id: Text
    uniprot_id: Text
    protein_length: int
    mass_da: int
    genomic_span_bp: int
    assembly: Text
    transcripts: list[Transcript]
    inheritance: Text
    verified: Text
    hgnc_id: Text
    sources: list[Text]
    cardiac: Text | None = None
    respiratory: Text | None = None
    research_status: Text | None = None
    symbol: Text
    subtype: Text
    protein: Text
    function: Text
    phenotype: Text
    reference: Text
    identifier: Text


class Row(Strict):
    label: Text
    n: Annotated[int, Field(gt=0, le=100_000_000)] | None = None
    events: Count | None = None
    reported: float | None = None
    digits: Annotated[int, Field(ge=0, le=8)] = 1
    predicted_class: bool | None = None
    prediction: Prob | None = None
    lower: float | None = None
    upper: float | None = None
    level: Annotated[float, Field(ge=0.8, le=0.999)] | None = None
    interval: Method | None = None

    @model_validator(mode="after")
    def check(self) -> Self:
        if self.events is not None and self.n is not None and self.events > self.n:
            raise ValueError("Events exceed denominator")
        if self.lower is not None and self.upper is not None and self.lower > self.upper:
            raise ValueError("Inverted interval")
        return self


class Report(Strict):
    id: ID
    version: Text
    title: Text
    gene: Text
    modality: Literal["AAV", "LNP", "AOC", "RNA", "Gene replacement", "Exon skipping", "Other"]
    reported_metrics: dict[str, float] = Field(default_factory=dict, max_length=30)
    metric_tolerance: Annotated[float, Field(ge=0, le=1)] = 1e-8
    source_meta: dict[str, str] = Field(default_factory=dict)
    source: Annotated[
        str,
        StringConstraints(
            pattern=r"^https://(doi\.org/10\.\d{4,9}/[^\s]+|pubmed\.ncbi\.nlm\.nih\.gov/\d+/?|pmc\.ncbi\.nlm\.nih\.gov/articles/PMC\d+/?|clinicaltrials\.gov/study/NCT\d{8})$"
        ),
    ]
    locator: Text
    license: Literal["CC-BY-4.0", "CC0-1.0", "CC-BY-NC-ND-4.0", "Facts-only", "Permission"]
    cohort: Text
    time: Text
    method: Text
    unit: Literal["percent", "fraction"]
    safety: bool
    independent: bool
    holdout: bool | None = None
    assumptions: list[Text] = Field(min_length=1, max_length=30)
    rows: list[Row] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_rows(self) -> Self:
        if len({r.label.casefold() for r in self.rows}) != len(self.rows):
            raise ValueError("Duplicate row label")
        for r in self.rows:
            for x in [r.reported, r.lower, r.upper]:
                if x is not None and not 0 <= x <= (100 if self.unit == "percent" else 1):
                    raise ValueError("Outside declared unit")
        return self


class Config(Strict):
    dataset_ids: list[ID] = Field(min_length=1, max_length=24)
    method: Method = "wilson"
    level: float = Field(default=0.95, ge=0.8, le=0.999)
    bootstrap: int = Field(default=500, ge=100, le=5000)
    seed: int = Field(default=42, ge=0, le=2**32 - 1)

    @model_validator(mode="after")
    def unique(self) -> Self:
        if len(set(self.dataset_ids)) != len(self.dataset_ids):
            raise ValueError("Duplicate dataset")
        return self


class Profile(Strict):
    device: Literal["cpu", "mps", "auto"] = "auto"
    batch: int = Field(default=64, ge=1, le=512)
    repetitions: int = Field(default=5, ge=2, le=100)
    threads: int = Field(default=2, ge=1, le=8)
    memory_mb: int = Field(default=2048, ge=128, le=16384)
    seconds: int = Field(default=60, ge=2, le=300)
