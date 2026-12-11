"""VeriClaim API (contract: .claude/context/spec-api.md).   uvicorn api.main:app --reload"""
from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator
from typing import Literal

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from api import auth, claims, notify
from vericlaim import config
from vericlaim.api_models import (AuditEvent, ClaimDetail, ClaimSummary, Clause, DocumentRequest, Health, Metrics, ReviewAction,
                                  Risk, Status)
from vericlaim.contract.clauses import load_clauses
from vericlaim.db import AuditRow, ClaimRow, DocumentDelivery, get_engine, utcnow
from vericlaim.models import Route

VERSION = "0.2.0"
TOTAL_STEPS = ("load", "validate", "agents", "store", "clauses", "decide")  # per-agent timings are inside "agents"

app = FastAPI(title="VeriClaim", version=VERSION)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["GET", "POST"],
                   allow_headers=["*"], allow_credentials=True)
app.include_router(auth.router)
signed_in = [Depends(auth.current_user)]
staff_only = [Depends(auth.staff)]
reviewer_only = [Depends(auth.reviewer)]


def session() -> Iterator[Session]:
    with Session(get_engine()) as db:
        yield db


def _mine(db: Session, claim_id: str, user: auth.User | None) -> None:
    """A client reaches only their own claims; anything else does not exist for them."""
    if user and user.role == "client" and claims.owner_of(claims.get_row(db, claim_id)) != user.name:
        raise claims.bad(f"unknown claim {claim_id}", 404)


def _client_name(user: auth.User | None) -> str | None:
    return user.name if user and user.role == "client" else None


def _public(summary: ClaimSummary) -> ClaimSummary:
    route = Route.human_review if summary.route == Route.fraud_review else summary.route
    return summary.model_copy(update={"route": route, "fraud_score": 0.0, "fraud_risk": "unknown"})


def _all(db: Session, owner: str | None = None) -> list[tuple[ClaimSummary, dict]]:
    out = []
    for row in db.exec(select(ClaimRow)).all():
        if owner and claims.owner_of(row) != owner:
            continue
        run = claims.latest_run(db, row.id)
        out.append((claims.summary(row, run), json.loads(run.decision_json)))
    return out


@app.get("/health", response_model=Health, operation_id="health")
def health():
    return Health(status="ok", llm_enabled=bool(config.LLM_MODEL), version=VERSION)


@app.get("/api/claims", response_model=list[ClaimSummary], operation_id="listClaims")
def list_claims(status: Status | None = None, route: Route | None = None, risk: Risk | None = None,
                q: str | None = None, sort: Literal["waiting", "created", "score"] | None = None,
                db: Session = Depends(session), user: auth.User | None = Depends(auth.current_user)):
    mine = _client_name(user)
    rows = [_public(s) if mine else s for s, _ in _all(db, mine)]
    rows = [s for s in rows
            if (not status or s.status == status) and (not route or s.route == route)
            and (not risk or s.fraud_risk == risk)
            and (not q or q.lower() in f"{s.claim_id} {s.policy_id}".lower())]
    if sort == "score":
        rows.sort(key=lambda s: s.fraud_score, reverse=True)
    elif sort == "created":
        rows.sort(key=lambda s: s.created_at, reverse=True)
    else:  # waiting longest first; claims that wait for nobody go last
        rows.sort(key=lambda s: (s.waiting_since or "9", s.claim_id))
    return rows


@app.post("/api/claims", response_model=ClaimSummary, operation_id="createClaim")
def create_claim(tasks: BackgroundTasks, claim: str = Form(...), files: list[UploadFile] = File(default_factory=list),
                 db: Session = Depends(session), user: auth.User | None = Depends(auth.current_user)):
    claim_id = claims.create(db, claim, files, owner=user.name if user else None)
    notify.received(db, tasks, claim_id)
    summary = claims.summary(claims.get_row(db, claim_id), claims.latest_run(db, claim_id))
    return _public(summary) if _client_name(user) else summary


@app.post("/api/claims/seed", response_model=list[ClaimSummary], operation_id="seedClaims", dependencies=reviewer_only)
def seed_claims(db: Session = Depends(session)):
    claims.seed(db)
    return [s for s, _ in _all(db)]


@app.get("/api/claims/{id}", response_model=ClaimDetail, operation_id="getClaim")
def get_claim(id: str, db: Session = Depends(session), user: auth.User | None = Depends(auth.current_user)):
    _mine(db, id, user)
    detail = claims.detail(db, id)
    return claims.for_client(detail) if _client_name(user) else detail


@app.post("/api/claims/{id}/reprocess", response_model=ClaimDetail, operation_id="reprocessClaim",
          dependencies=reviewer_only, responses={409: {"description": "Claim is closed"}})
def reprocess_claim(id: str, drop: Literal["estimate", "image"] | None = None, llm: Literal["off"] | None = None,
                    db: Session = Depends(session)):
    claims.reprocess(db, id, drop, llm == "off")
    return claims.detail(db, id)


@app.post("/api/claims/{id}/review", response_model=AuditEvent, operation_id="reviewClaim",
          responses={409: {"description": "Claim is closed or the pipeline decision is undetermined"}})
def review_claim(id: str, body: ReviewAction, tasks: BackgroundTasks, db: Session = Depends(session),
                 user: auth.User | None = Depends(auth.reviewer)):
    if user:  # the audit trail names the signed-in account, not what the browser typed
        body = body.model_copy(update={"reviewer": user.name})
    with claims.write_lock:
        event = _review(db, id, body)
    if body.action == "request_documents":
        notify.queue_document_request(db, tasks, id, event.id)
    else:
        notify.reviewed(db, tasks, id)
    return event


def _review(db: Session, id: str, body: ReviewAction) -> AuditEvent:
    row = claims.lock_open_claim(db, id)
    reason = (body.reason or "").strip()
    reviewer = body.reviewer.strip()
    if body.action != "confirm" and len(reason) < 10:
        raise claims.bad("a reason of at least 10 characters is required")
    if body.action == "override" and body.final_decision is None:
        raise claims.bad("final_decision is required to override")
    if not reviewer:
        raise claims.bad("reviewer is required")

    payload = {"action": body.action, "reviewer": reviewer}
    if reason:
        payload["reason"] = reason
    if body.action == "request_documents":
        row.status = "in_review"
    else:
        final, amount = body.final_decision, body.eligible_amount_eur
        if body.action == "confirm":
            decision = json.loads(claims.latest_run(db, id).decision_json)
            final, amount = decision["coverage_decision"], decision["eligible_amount_eur"]
            if final not in ("covered", "not_covered"):
                raise claims.bad("a final decision is required to close this claim", 409)
        row.status, row.final_decision = "closed", final
        row.final_amount = amount if final == "covered" else None
        payload["final_decision"] = row.final_decision
        if row.final_amount is not None:
            payload["eligible_amount_eur"] = row.final_amount
    db.add(row)
    event = AuditRow(claim_id=id, actor=reviewer,
                     type={"confirm": "confirmed", "override": "overridden",
                           "request_documents": "documents_requested"}[body.action],
                     payload_json=json.dumps(payload))
    db.add(event)
    if body.action == "request_documents":
        db.flush()
        db.add(DocumentDelivery(request_id=event.id))
    db.commit()  # status and audit row in the same transaction
    db.refresh(event)
    return claims.to_event(event)


@app.post("/api/claims/{id}/documents", response_model=ClaimDetail, operation_id="submitDocuments")
def submit_documents(id: str, request_id: int = Form(...), files: list[UploadFile] = File(...),
                     db: Session = Depends(session), user: auth.User | None = Depends(auth.current_user)):
    owner = _client_name(user)
    if not owner:
        raise claims.bad("only the claimant can submit requested documents", 403)
    _mine(db, id, user)
    claims.submit_documents(db, id, request_id, files, owner)
    return claims.for_client(claims.detail(db, id))


@app.post("/api/claims/{id}/documents/{request_id}/retry-notice", response_model=DocumentRequest,
          operation_id="retryDocumentNotice", dependencies=reviewer_only)
def retry_document_notice(id: str, request_id: int, tasks: BackgroundTasks, db: Session = Depends(session)):
    with claims.write_lock:
        row = claims.lock_open_claim(db, id)
        request = claims.pending_document_request(db, row)
        if request is None or request.id != request_id or not request.can_retry:
            raise claims.bad("this document request cannot be retried", 409)
        delivery = db.get(DocumentDelivery, request_id) or DocumentDelivery(request_id=request_id)
        delivery.status, delivery.updated_at = "pending", utcnow()
        db.add(delivery)
        db.commit()
        notify.queue_document_request(db, tasks, id, request_id)
    return request.model_copy(update={"delivery": "pending", "can_retry": False})


@app.get("/api/claims/{id}/audit", response_model=list[AuditEvent], operation_id="getAudit", dependencies=staff_only)
def get_audit(id: str, db: Session = Depends(session)):
    claims.get_row(db, id)
    return claims.audit_trail(db, id)


@app.get("/api/files/{claim_id}/{name}", operation_id="getFile", response_class=FileResponse)
def get_file(claim_id: str, name: str, db: Session = Depends(session),
             user: auth.User | None = Depends(auth.current_user)):
    _mine(db, claim_id, user)
    row = claims.get_row(db, claim_id)
    if name not in json.loads(row.claim_json).get("attachments", []):
        raise claims.bad("file not found", 404)
    folder = claims.claim_dir(claim_id).resolve()
    path = (folder / name).resolve()
    if path.parent != folder or not path.is_file() or name.lower() == "claim.json":
        raise claims.bad("file not found", 404)
    headers = {"X-Content-Type-Options": "nosniff"}
    if path.suffix.lower() != ".pdf":
        headers["Content-Security-Policy"] = "sandbox"  # an uploaded SVG opened directly cannot run scripts
    return FileResponse(path, headers=headers)


@app.get("/api/clauses", response_model=list[Clause], operation_id="listClauses", dependencies=signed_in)
def list_clauses():
    return [Clause(id=c.id, title=c.title, text=c.text) for c in load_clauses().values()]


@app.get("/api/metrics", response_model=Metrics, operation_id="getMetrics", dependencies=staff_only)
def metrics(db: Session = Depends(session)):
    rows = _all(db)
    total = len(rows)
    automatic = sum(s.route == Route.automatic for s, _ in rows)
    times = [sum(d["trace"]["timings_ms"].get(step, 0) for step in TOTAL_STEPS) for _, d in rows]
    report = config.RESULTS_DIR / "eval-report.json"
    try:
        evaluation = json.loads(report.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        evaluation = None
    return {"live": {"counts_by_label": Counter(s.label for s, _ in rows),
                     "counts_by_route": Counter(s.route.value for s, _ in rows),
                     "automation_rate": automatic / total if total else 0.0,
                     "review_rate": (total - automatic) / total if total else 0.0,
                     "avg_processing_ms": sum(times) / total if total else 0.0},
            "eval": evaluation}
