"""Claim processing and persistence behind the routes: pipeline runs, uploads, database rows."""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import tempfile
import threading
from contextlib import ExitStack
from datetime import date, datetime, timezone
from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlalchemy import func, update
from sqlmodel import Session, select

from vericlaim import config, orchestrator
from vericlaim.api_models import AuditEvent, ClaimDetail, ClaimSummary, DocumentRequest
from vericlaim.db import AuditRow, ClaimRow, DecisionRun, DocumentDelivery, utcnow
from vericlaim.ingestion import classify_attachment, load_case, load_folder
from vericlaim.ingestion.validate import ALLOWED_EXTENSIONS
from vericlaim.models import Claim, ErrorState

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")  # also keeps storage/<id> inside storage/
SEED_IDS = [f"CLM-SYN-00{i}" for i in range(1, 5)]
_pipeline_lock = threading.Lock()  # one run at a time: "llm=off" changes global settings
write_lock = threading.RLock()  # serialize creation, reviews, and commits
PHOTO_ZONES = {"avant", "avant gauche", "avant droit", "arriere", "arriere gauche", "arriere droit",
               "lateral gauche", "lateral droit", "moteur"}


def bad(reason: str, status: int = 422) -> HTTPException:
    return HTTPException(status_code=status, detail=reason)


def claim_dir(claim_id: str) -> Path:
    if not ID_RE.match(claim_id):
        raise bad("invalid claim id")
    return config.STORAGE_DIR / claim_id


def get_row(db: Session, claim_id: str) -> ClaimRow:
    row = db.get(ClaimRow, claim_id)
    if row is None:
        raise bad(f"unknown claim {claim_id}", 404)
    return row


def lock_open_claim(db: Session, claim_id: str) -> ClaimRow:
    # The conditional write locks the open row until the decision and audit commit together.
    result = db.exec(update(ClaimRow).where(ClaimRow.id == claim_id, ClaimRow.status != "closed")
                     .values(status=ClaimRow.status))
    row = get_row(db, claim_id)
    if result.rowcount == 0:
        raise bad("claim is closed", 409)
    db.refresh(row)
    return row


def latest_run(db: Session, claim_id: str) -> DecisionRun:
    return db.exec(select(DecisionRun).where(DecisionRun.claim_id == claim_id)
                   .order_by(DecisionRun.id.desc())).first()


def owner_of(row: ClaimRow) -> str | None:
    return json.loads(row.claim_json).get("owner")


def for_client(detail: ClaimDetail) -> ClaimDetail:
    """What a claimant may see of their own claim: the outcome and their files, never the risk analysis."""
    d = detail.model_dump(mode="json")
    summary, decision, store = d["summary"], d["decision"], d["store"]
    for block in (summary, decision):
        block["fraud_score"], block["fraud_risk"] = 0.0, "unknown"
        if block["route"] == "fraud_review":  # a claimant only learns that a person will look at it
            block["route"] = "human_review"
    automatic = decision["route"] == "automatic"
    decision.update(fraud_signals=[], citations=[], error_states=[], trace={}, confidence=0.0,
                    explanation=decision["explanation"].split(" [")[0] if automatic
                    else "Votre dossier est en cours d'examen par notre équipe.",
                    letter_draft=decision["letter_draft"] if automatic else "")
    store.update(fraud={"score": 0.0, "signals": []}, consistency={"status": "consistent", "issues": []},
                 evidences=[e for e in store["evidences"] if e["source_type"] == "image"])
    for e in store["evidences"]:
        e["attributes"].pop("also_used_in", None)  # would name another person's claim
    for event in d["audit"]:
        event["actor"], event["payload"] = "VeriClaim", {}
    if request := d["document_request"]:
        request.update(delivery=None, can_retry=False)
    return ClaimDetail.model_validate(d)


def to_event(a: AuditRow) -> AuditEvent:
    return AuditEvent(id=a.id, claim_id=a.claim_id, at=a.at, actor=a.actor, type=a.type,
                      payload=json.loads(a.payload_json))


def audit_trail(db: Session, claim_id: str) -> list[AuditEvent]:
    rows = db.exec(select(AuditRow).where(AuditRow.claim_id == claim_id).order_by(AuditRow.id)).all()
    return [to_event(a) for a in rows]


def pending_document_request(db: Session, row: ClaimRow) -> DocumentRequest | None:
    if row.status == "closed":
        return None
    event = db.exec(select(AuditRow).where(
        AuditRow.claim_id == row.id, AuditRow.type.in_(("documents_requested", "documents_submitted")),
    ).order_by(AuditRow.id.desc()).limit(1)).first()
    if event is None or event.type != "documents_requested":
        return None
    delivery = db.get(DocumentDelivery, event.id)
    status = delivery.status if delivery else "unavailable"
    stale = delivery is not None and status == "pending" and (
        datetime.now(timezone.utc) - datetime.fromisoformat(delivery.updated_at.replace("Z", "+00:00"))
    ).total_seconds() >= config.DOCUMENT_EMAIL_RETRY_AFTER_S
    return DocumentRequest(id=event.id, reason=json.loads(event.payload_json)["reason"], delivery=status,
                           can_retry=bool(owner_of(row)) and (status in ("failed", "unavailable") or stale))


def summary(row: ClaimRow, run: DecisionRun) -> ClaimSummary:
    c, d = Claim.model_validate_json(row.claim_json), json.loads(run.decision_json)
    return ClaimSummary(
        claim_id=row.id, policy_id=c.policy_id, incident_type=c.incident.type,
        incident_date=c.incident.date.isoformat(), declared_amount_eur=c.estimated_amount_eur,
        label=d["label"], route=d["route"], coverage_decision=d["coverage_decision"], fraud_risk=d["fraud_risk"],
        fraud_score=d["fraud_score"], status=row.status, created_at=row.created_at,
        waiting_since=row.created_at if row.status == "in_review" else None)


def detail(db: Session, claim_id: str) -> ClaimDetail:
    row = get_row(db, claim_id)
    run = latest_run(db, claim_id)
    folder = claim_dir(claim_id)
    attachments = []
    for name in json.loads(run.files_json):
        kind = classify_attachment(folder / name)
        attachments.append({"name": name, "kind": "other" if kind == "unknown" else kind,
                            "url": f"/api/files/{claim_id}/{name}"})
    final = row.final_decision if row.status == "closed" and row.final_decision in ("covered", "not_covered") else None
    amount = row.final_amount if final == "covered" else None
    return ClaimDetail(summary=summary(row, run), claim=json.loads(row.claim_json), store=json.loads(run.store_json),
                       decision=json.loads(run.decision_json), final_decision=final,
                       final_amount_eur=amount if amount is not None and math.isfinite(amount) else None,
                       attachments=attachments, audit=audit_trail(db, claim_id),
                       document_request=pending_document_request(db, row))


def _stored_zones(row: ClaimRow | None) -> dict[str, str]:
    return json.loads(row.claim_json).get("photo_zones", {}) if row else {}


def _known_images(db: Session, claim_id: str) -> dict[str, str]:
    """sha256 -> id of an earlier claim holding the same image file (the synthetic cases share drawings)."""
    if claim_id in SEED_IDS:
        return {}
    # run ids give a strict order; created_at only has one-second precision
    first_run = dict(db.exec(select(DecisionRun.claim_id, func.min(DecisionRun.id))
                             .group_by(DecisionRun.claim_id)).all())
    mine = first_run.get(claim_id)
    known: dict[str, str] = {}
    for row in sorted(db.exec(select(ClaimRow)).all(), key=lambda r: first_run.get(r.id, 0)):
        if row.id == claim_id or row.id in SEED_IDS or (mine and first_run.get(row.id, 0) > mine):
            continue
        for name in json.loads(row.claim_json).get("attachments", []):
            path = config.STORAGE_DIR / row.id / name
            if path.is_file() and classify_attachment(path) == "image":
                known.setdefault(hashlib.sha256(path.read_bytes()).hexdigest(), row.id)
    return known


def record(db: Session, claim: Claim, target, names: list[str], event: str, payload: dict,
           llm_off=False, *, seeded_reprocess: bool = False, zones: dict[str, str] | None = None,
           owner: str | None = None, expected_run_id: int | None = None) -> None:
    """Run the pipeline and write claim + decision run + audit event in one transaction."""
    with _pipeline_lock:
        zones = zones if zones is not None else _stored_zones(db.get(ClaimRow, claim.claim_id))
        known = _known_images(db, claim.claim_id)
        saved = config.LLM_MODEL, config.VLM_MODEL
        if llm_off:
            config.LLM_MODEL = config.VLM_MODEL = ""
        try:
            decision, store = orchestrator.process_full(
                target, zones=zones, known_images=known, seeded_reprocess=seeded_reprocess,
            )
        finally:
            config.LLM_MODEL, config.VLM_MODEL = saved
    claim = claim.model_copy(update={"attachments": names})
    status = "processed" if decision.route.value == "automatic" else "in_review"
    with write_lock, ExitStack() as undo_files:
        row = lock_open_claim(db, claim.claim_id) if expected_run_id is not None else db.get(ClaimRow, claim.claim_id)
        if expected_run_id is not None and latest_run(db, claim.claim_id).id != expected_run_id:
            raise bad("the claim was reprocessed, reload and try again", 409)
        if row is None:
            stored = claim.model_dump(mode="json")
            if zones:
                stored["photo_zones"] = zones
            if owner:
                stored["owner"] = owner
            row = ClaimRow(id=claim.claim_id, claim_json=json.dumps(stored), status=status)
        else:
            request = pending_document_request(db, row)
            if event == "documents_submitted":
                if request is None or request.id != payload["request_id"]:
                    raise bad("the document request has changed, reload and try again", 409)
                stored = json.loads(row.claim_json)
                for name in payload["files"]:
                    dest = claim_dir(claim.claim_id) / name
                    (target / name).replace(dest)
                    undo_files.callback(dest.unlink, missing_ok=True)
                stored["attachments"] = names
                row.claim_json = json.dumps(stored)
            elif request is not None:
                status = "in_review"  # A diagnostic reprocess does not fulfill a document request.
            row.status, row.final_decision, row.final_amount = status, None, None
        db.add(row)
        db.flush()
        db.add(DecisionRun(claim_id=claim.claim_id, store_json=store.model_dump_json(),
                           decision_json=json.dumps(decision.to_output()), files_json=json.dumps(names)))
        actor = (owner or "system") if event == "documents_submitted" else "system"
        db.add(AuditRow(claim_id=claim.claim_id, at=utcnow(), actor=actor, type=event,
                        payload_json=json.dumps(payload)))
        db.commit()
        undo_files.pop_all()  # Files now belong to the committed claim.


def _claim_id_taken(db: Session, claim_id: str) -> bool:
    # IDs that differ only by case can share one directory on Windows and macOS.
    return db.exec(select(ClaimRow.id).where(func.lower(ClaimRow.id) == claim_id.lower())).first() is not None


def seed(db: Session) -> None:
    """Load the 4 synthetic cases once; existing claims are left untouched."""
    with write_lock:
        for claim_id in SEED_IDS:
            if _claim_id_taken(db, claim_id):
                continue
            case = load_case(claim_id)
            folder = claim_dir(claim_id)
            folder.mkdir(parents=True, exist_ok=True)
            names = []
            for f in case.files:
                if f.is_file():
                    shutil.copyfile(f, folder / f.name)
                    names.append(f.name)
            record(db, case.claim, claim_id, names, "processed", {"origin": "synthetic_seed"})


def _read_upload(f: UploadFile, used: dict[str, bytes]) -> None:
    name = Path((f.filename or "").replace("\\", "/")).name  # strip any directory part
    if not name or name.startswith("."):
        raise bad("upload without a usable file name")
    if Path(name).suffix.lower() not in ALLOWED_EXTENSIONS - {".json"}:
        raise bad(f"file type not allowed: {name}")
    if name in used:
        raise bad(f"duplicate file name: {name}")
    data = f.file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise bad(f"file too large (> {config.MAX_UPLOAD_BYTES // 1024 // 1024} MB): {name}")
    used[name] = data


def create(db: Session, claim_json: str, files: list[UploadFile], owner: str | None = None) -> str:
    with write_lock:
        return _create(db, claim_json, files, owner)


def _create(db: Session, claim_json: str, files: list[UploadFile], owner: str | None) -> str:
    try:
        raw = json.loads(claim_json)
    except json.JSONDecodeError as e:
        raise bad(f"claim is not valid JSON: {e.msg}")
    if not isinstance(raw, dict):
        raise bad("claim JSON must be an object")
    claim_id = raw.get("claim_id")
    if not isinstance(claim_id, str) or not ID_RE.match(claim_id):
        raise bad("claim_id is required (letters, digits, '-' or '_', max 64)")
    if _claim_id_taken(db, claim_id):
        raise bad(f"claim {claim_id} already exists", 409)
    if len(files) > config.MAX_UPLOAD_FILES:
        raise bad(f"too many files (max {config.MAX_UPLOAD_FILES})")
    uploads: dict[str, bytes] = {}
    for f in files:
        _read_upload(f, uploads)
    raw["attachments"] = list(uploads)  # uploads replace declared paths
    zones = raw.pop("photo_zones", None) or {}
    if not isinstance(zones, dict) or any(name not in uploads or zone not in PHOTO_ZONES
                                          for name, zone in zones.items()):
        raise bad("photo_zones must map an uploaded file name to a known zone")

    with tempfile.TemporaryDirectory(prefix="vericlaim-") as tmp:
        tmp_dir = Path(tmp)
        for name, data in uploads.items():
            (tmp_dir / name).write_bytes(data)
        (tmp_dir / "claim.json").write_text(json.dumps(raw), encoding="utf-8")
        loaded = load_folder(tmp_dir)
        issues = [i.message for i in loaded.check() if i.state == ErrorState.invalid_input]
        if issues or loaded.claim is None:
            raise bad("; ".join(issues) or "claim is not processable")
        if loaded.claim.incident.date > date.today():
            raise bad("incident date is in the future")
        folder = claim_dir(claim_id)
        shutil.rmtree(folder, ignore_errors=True)  # leftovers of an unrecorded attempt
        shutil.copytree(tmp_dir, folder)
        record(db, loaded.claim, folder, list(uploads), "processed", {}, zones=zones, owner=owner)
    return claim_id


def reprocess(db: Session, claim_id: str, drop: str | None, llm_off: bool) -> None:
    """Re-run on the stored files ("break it" demo). Stored files are never deleted."""
    row = get_row(db, claim_id)
    run_id = latest_run(db, claim_id).id
    db.refresh(row)
    if row.status == "closed":
        raise bad("claim is closed", 409)
    claim = Claim.model_validate_json(row.claim_json)
    seeded_reprocess = False
    if claim_id == orchestrator.REVIEWED_DEMO_CLAIM_ID:
        initial_payload = db.exec(
            select(AuditRow.payload_json).where(AuditRow.claim_id == claim_id, AuditRow.type == "processed")
            .order_by(AuditRow.id).limit(1)
        ).first()
        seeded_reprocess = json.loads(initial_payload or "{}").get("origin") == "synthetic_seed"
    source = claim_dir(claim_id)
    names = [n for n in claim.attachments if (source / n).is_file()]  # the original uploads
    if drop:
        names = [n for n in names if classify_attachment(source / n) != drop]
    with tempfile.TemporaryDirectory(prefix="vericlaim-") as tmp:
        tmp_dir = Path(tmp)
        for n in names:
            shutil.copyfile(source / n, tmp_dir / n)
        payload = claim.model_dump(mode="json") | {"attachments": names}
        (tmp_dir / "claim.json").write_text(json.dumps(payload), encoding="utf-8")
        record(db, claim, tmp_dir, names, "reprocessed",
               {k: v for k, v in {"drop": drop, "llm": "off" if llm_off else None}.items() if v},
               llm_off, seeded_reprocess=seeded_reprocess, expected_run_id=run_id)


def submit_documents(db: Session, claim_id: str, request_id: int, files: list[UploadFile], owner: str) -> None:
    row = get_row(db, claim_id)
    run_id = latest_run(db, claim_id).id
    db.refresh(row)
    request = pending_document_request(db, row)
    if request is None or request.id != request_id:
        raise bad("no matching open document request", 409)
    claim = Claim.model_validate_json(row.claim_json)
    if not files or len(claim.attachments) + len(files) > config.MAX_UPLOAD_FILES:
        raise bad(f"provide at least one file, up to {config.MAX_UPLOAD_FILES} per claim")
    uploads: dict[str, bytes] = {}
    for f in files:
        _read_upload(f, uploads)
    new_names = {name.casefold() for name in uploads}
    if len(new_names) != len(uploads) or new_names.intersection(name.casefold() for name in claim.attachments):
        raise bad("use a different name for each new file", 409)
    if any(not contents for contents in uploads.values()):
        raise bad("uploaded files must not be empty")

    source = claim_dir(claim_id)
    with tempfile.TemporaryDirectory(prefix="vericlaim-documents-", dir=config.STORAGE_DIR) as tmp:
        stage = Path(tmp)
        names = [*claim.attachments, *uploads]
        for name in claim.attachments:
            if (source / name).is_file():
                shutil.copyfile(source / name, stage / name)
        for name, contents in uploads.items():
            (stage / name).write_bytes(contents)
        (stage / "claim.json").write_text(claim.model_copy(update={"attachments": names}).model_dump_json(),
                                        encoding="utf-8")
        record(db, claim, stage, names, "documents_submitted", {"request_id": request_id, "files": list(uploads)},
               owner=owner, expected_run_id=run_id)
