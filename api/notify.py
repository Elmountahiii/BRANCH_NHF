"""Messages to the person who filed a claim. Wording is neutral: never the risk analysis."""
from __future__ import annotations

from fastapi import BackgroundTasks
from sqlmodel import Session

from api import claims
from vericlaim import config, mailer
from vericlaim.db import ClaimRow, UserRow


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
        body = f"Bonjour,\n\n{text}\n\nSuivi : {config.APP_URL}/claims/{row.id}\n\nVeriClaim"
        tasks.add_task(mailer.send, account.email, f"Dossier {row.id} : {subject}", body)


def received(db: Session, tasks: BackgroundTasks, claim_id: str) -> None:
    row = claims.get_row(db, claim_id)
    if row.status == "in_review":
        _queue(db, tasks, row, "reçu", "Nous avons reçu votre dossier. Une personne de notre équipe va l'examiner.")
        return
    d = claims.detail(db, claim_id).decision
    _queue(db, tasks, row, "décision", _outcome(d.coverage_decision.value, d.eligible_amount_eur))


def reviewed(db: Session, tasks: BackgroundTasks, claim_id: str, action: str, reason: str) -> None:
    row = claims.get_row(db, claim_id)
    if action == "request_documents":  # the reviewer's own words are the request
        _queue(db, tasks, row, "pièces demandées", f"Il nous manque des pièces pour traiter votre dossier :\n{reason}")
    else:
        _queue(db, tasks, row, "décision", _outcome(row.final_decision, row.final_amount))
