"""Shared contract between Dev A (evidence side) and Dev B (decision side).

Change only through a PR approved by the other developer.
Mirrors contracts/evidence-store.schema.json and adds the Decision output.
"""
from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

EVIDENCE_ID_PATTERN = r"^ev-[a-z0-9-]+$"
CLAUSE_ID_PATTERN = r"^C-\d{2}$"

# Fixed evidence IDs that the rules rely on. Image evidence uses ev-image-<file-stem>.
EVIDENCE_REGISTRY = {
    "ev-form-incident-date",
    "ev-form-incident-type",
    "ev-form-declared-amount",
    "ev-form-description",
    "ev-policy-coverage",
    "ev-policy-period",
    "ev-policy-deductible",
    "ev-pdf-estimate-amount",
    "ev-pdf-estimate-date",
    "ev-pdf-estimate-zone",
}
IMAGE_EVIDENCE_PREFIX = "ev-image-"


def is_registered_evidence_id(evidence_id: str) -> bool:
    return evidence_id in EVIDENCE_REGISTRY or evidence_id.startswith(IMAGE_EVIDENCE_PREFIX)


# ---------- Inputs ----------

class Incident(BaseModel):
    date: date
    type: str
    description: str = Field(min_length=1)


class Claim(BaseModel):
    claim_id: str
    policy_id: str
    incident: Incident
    estimated_amount_eur: float = Field(gt=0)
    attachments: list[str] = []
    reported_by: str | None = None


class Policy(BaseModel):
    policy_id: str
    product: str
    effective_from: date
    effective_to: date
    coverage: list[str]
    deductible_eur: float = Field(ge=0)


# ---------- EvidenceStore (official contract) ----------

SourceType = Literal["form", "image", "pdf", "audio", "contract"]


class Evidence(BaseModel):
    evidence_id: str = Field(pattern=EVIDENCE_ID_PATTERN)
    source_type: SourceType
    source_ref: str | None = None
    claim: str
    confidence: float = Field(ge=0, le=1)
    attributes: dict[str, Any] = {}


class FraudBlock(BaseModel):
    score: float = Field(ge=0, le=1)
    signals: list[str] = []


class ConsistencyBlock(BaseModel):
    status: Literal["consistent", "ambiguous", "inconsistent"]
    issues: list[str] = []


class EvidenceStore(BaseModel):
    claim_id: str
    domain: Literal["auto"] = "auto"
    evidences: list[Evidence]
    fraud: FraudBlock = FraudBlock(score=0.0)
    consistency: ConsistencyBlock = ConsistencyBlock(status="consistent")

    @field_validator("evidences")
    @classmethod
    def unique_ids(cls, v: list[Evidence]) -> list[Evidence]:
        ids = [e.evidence_id for e in v]
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            raise ValueError(f"duplicate evidence_id: {sorted(dupes)}")
        return v

    def get(self, evidence_id: str) -> Evidence | None:
        return next((e for e in self.evidences if e.evidence_id == evidence_id), None)

    def ids(self) -> set[str]:
        return {e.evidence_id for e in self.evidences}


# ---------- Decision output (Dev B produces, UI/API consume) ----------

class CoverageDecision(str, Enum):
    covered = "covered"
    not_covered = "not_covered"
    undetermined = "undetermined"


class Route(str, Enum):
    automatic = "automatic"
    human_review = "human_review"
    fraud_review = "fraud_review"


class ErrorState(str, Enum):
    invalid_input = "invalid_input"
    low_quality = "low_quality"
    extraction_failed = "extraction_failed"
    citation_invalid = "citation_invalid"
    needs_human_review = "needs_human_review"


class FraudSignal(BaseModel):
    code: str
    weight: float = Field(ge=0, le=1)
    evidence_ids: list[str]
    text: str  # describes an inconsistency; never states that fraud occurred


class Trace(BaseModel):
    timings_ms: dict[str, float] = {}
    llm_calls: int = 0
    tokens: int = 0
    est_cost_eur: float = 0.0


class Decision(BaseModel):
    claim_id: str
    coverage_decision: CoverageDecision
    route: Route
    fraud_score: float = Field(ge=0, le=1)
    fraud_risk: Literal["low", "medium", "high", "unknown"]
    fraud_signals: list[FraudSignal] = []
    eligible_amount_eur: float | None = None
    citations: list[str] = []
    missing_evidence: list[str] = []
    confidence: float = Field(ge=0, le=1)
    error_states: list[ErrorState] = []
    explanation: str = ""
    letter_draft: str = ""
    trace: Trace = Trace()

    @property
    def needs_human_review(self) -> bool:
        return self.route != Route.automatic

    @property
    def label(self) -> str:
        """3-class label for the UI: COVERED / NOT_COVERED / HUMAN_REVIEW."""
        if self.route != Route.automatic:
            return "HUMAN_REVIEW"
        return {"covered": "COVERED", "not_covered": "NOT_COVERED"}.get(
            self.coverage_decision.value, "HUMAN_REVIEW"
        )

    def to_output(self) -> dict[str, Any]:
        out = self.model_dump(mode="json")
        out["needs_human_review"] = self.needs_human_review
        out["label"] = self.label
        return out
