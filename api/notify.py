"""Messages to the person who filed a claim. Wording is neutral: never the risk analysis."""
from __future__ import annotations

from fastapi import BackgroundTasks
from sqlalchemy import update
from sqlmodel import Session

from api import claims
from vericlaim import config, mailer
from vericlaim.db import ClaimRow, DocumentDelivery, UserRow, get_engine, utcnow


def _outcome(decision: str, amount: float | None) -> str:
    if decision == "covered":
        return "Votre sinistre est pris en charge" + (f" : {amount:.2f} EUR." if amount is not None else ".")
    if decision == "not_covered":
        return "Votre sinistre n'est pas pris en charge par votre contrat."
    return "Votre dossier a été traité."


def _queue(db: Session, tasks: BackgroundTasks, row: ClaimRow, subject: str, text: str) -> None:
    owner = claims.owner_of(row)
    account = db.get(UserRow, owner) if owner else None
    if account and account.email:
        tasks.add_task(mailer.send, account.email, f"Dossier {row.id} : {subject}", _body(row.id, text))


def _body(claim_id: str, text: str) -> str:
    return f"Bonjour,\n\n{text}\n\nSuivi : {config.APP_URL}/claims/{claim_id}\n\nVeriClaim"


def received(db: Session, tasks: BackgroundTasks, claim_id: str) -> None:
    row = claims.get_row(db, claim_id)
    if row.status == "in_review":
        _queue(db, tasks, row, "reçu", "Nous avons reçu votre dossier. Une personne de notre équipe va l'examiner.")
        return
    d = claims.detail(db, claim_id).decision
    _queue(db, tasks, row, "décision", _outcome(d.coverage_decision.value, d.eligible_amount_eur))


def reviewed(db: Session, tasks: BackgroundTasks, claim_id: str) -> None:
    row = claims.get_row(db, claim_id)
    _queue(db, tasks, row, "décision", _outcome(row.final_decision, row.final_amount))


def queue_document_request(db: Session, tasks: BackgroundTasks, claim_id: str, request_id: int) -> None:
    delivery = db.get(DocumentDelivery, request_id)
    tasks.add_task(_deliver_document_request, claim_id, request_id, delivery.updated_at)


def _deliver_document_request(claim_id: str, request_id: int, attempt: str) -> None:
    with Session(get_engine()) as db:
        row = claims.get_row(db, claim_id)
        request = claims.pending_document_request(db, row)
        if request is None or request.id != request_id:
            return
        owner = claims.owner_of(row)
        account = db.get(UserRow, owner) if owner else None
        address = account.email if account else None
    status = "unavailable"
    if address and config.SMTP_HOST:
        body = _body(claim_id, f"Il nous manque des pièces pour traiter votre dossier :\n{request.reason}")
        status = "sent" if mailer.send(address, f"Dossier {claim_id} : pièces demandées", body) else "failed"
    with Session(get_engine()) as db:
        db.exec(update(DocumentDelivery).where(
            DocumentDelivery.request_id == request_id, DocumentDelivery.updated_at == attempt,
            DocumentDelivery.status == "pending",
        ).values(status=status, updated_at=utcnow()))
        db.commit()
