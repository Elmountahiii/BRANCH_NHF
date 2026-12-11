"""Request/response models of the API (spec-api.md). The frontend types are generated from these."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from vericlaim.models import Claim, CoverageDecision, Decision, EvidenceStore, Route

Label = Literal["COVERED", "NOT_COVERED", "HUMAN_REVIEW"]
Risk = Literal["low", "medium", "high", "unknown"]
Status = Literal["processed", "in_review", "closed"]
FinalDecision = Literal["covered", "not_covered"]
EventType = Literal["processed", "reprocessed", "confirmed", "overridden", "documents_requested", "documents_submitted"]
DeliveryStatus = Literal["pending", "sent", "failed", "unavailable"]


class Health(BaseModel):
    status: str
    llm_enabled: bool
    version: str


class ClaimSummary(BaseModel):
    claim_id: str
    policy_id: str
    incident_type: str
    incident_date: str
    declared_amount_eur: float
    label: Label
    route: Route
    coverage_decision: CoverageDecision
    fraud_risk: Risk
    fraud_score: float
    status: Status
    created_at: str
    waiting_since: str | None


class DecisionOutput(Decision):
    needs_human_review: bool = Field()
    label: Label = Field()


class Attachment(BaseModel):
    name: str
    kind: Literal["image", "estimate", "other"]
    url: str


class AuditEvent(BaseModel):
    id: int
    claim_id: str
    at: str
    actor: str
    type: EventType
    payload: dict[str, Any]


class DocumentRequest(BaseModel):
    id: int
    reason: str
    delivery: DeliveryStatus | None = None
    can_retry: bool = False


class ClaimDetail(BaseModel):
    summary: ClaimSummary
    claim: Claim
    store: EvidenceStore
    decision: DecisionOutput
    final_decision: FinalDecision | None
    final_amount_eur: float | None
    attachments: list[Attachment]
    audit: list[AuditEvent]
    document_request: DocumentRequest | None = None


class ReviewAction(BaseModel):
    action: Literal["confirm", "override", "request_documents"]
    final_decision: FinalDecision | None = None
    eligible_amount_eur: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    reason: str | None = Field(default=None, max_length=2000)
    reviewer: str = Field(min_length=1, max_length=100)


class Clause(BaseModel):
    id: str
    title: str
    text: str


class LiveMetrics(BaseModel):
    counts_by_label: dict[str, int]
    counts_by_route: dict[str, int]
    automation_rate: float
    review_rate: float
    avg_processing_ms: float


class Metrics(BaseModel):
    live: LiveMetrics
    eval: dict[str, Any] | None
