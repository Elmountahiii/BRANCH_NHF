"""Score evidence-backed risk indicators using noisy-OR."""
from collections.abc import Iterable
from datetime import date, datetime
from math import prod
from typing import Literal

from vericlaim import config
from vericlaim.models import EvidenceStore, FraudBlock, FraudSignal
from vericlaim.reasoning.consistency import Check

Risk = Literal["low", "medium", "high", "unknown"]

_REQUIRED_CHECKS = {"missing_description", "missing_image", "missing_estimate"}
_COMPARISONS = {
    "amount_mismatch": (0.35, "Le montant déclaré diffère du montant du devis."),
    "estimate_before_incident": (0.30, "La date du devis précède la date déclarée du sinistre."),
    "damage_not_visible": (0.20, "Aucun dommage n’est visible sur les photos citées de la zone indiquée."),
    "severity_mismatch": (0.15, "La gravité décrite diffère de celle observée sur les photos citées."),
    "zone_mismatch": (0.15, "La zone décrite diffère de celle indiquée dans les pièces citées."),
}


def _date(value: object) -> date | None:
    if not isinstance(value, str):
        return None
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"  # Python 3.10 requires an explicit UTC offset.
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        return None


def _reuse_signals(store: EvidenceStore) -> list[FraudSignal]:
    reused = [e for e in store.evidences if e.attributes.get("also_used_in")]
    if not reused:
        return []
    others = ", ".join(sorted({str(e.attributes["also_used_in"]) for e in reused}))
    return [FraudSignal(code="photo_reused", weight=config.PHOTO_REUSED_WEIGHT,
                        evidence_ids=[e.evidence_id for e in reused],
                        text=f"Une photo jointe figure déjà dans un autre dossier ({others}).")]


def _timing_signals(store: EvidenceStore) -> list[FraudSignal]:
    incident = store.get("ev-form-incident-date")
    if incident is None or (incident_date := _date(incident.attributes.get("incident_date"))) is None:
        return []

    signals = []
    period = store.get("ev-policy-period")
    if period is not None and (start := _date(period.attributes.get("effective_from"))) is not None:
        elapsed = (incident_date - start).days
        if 0 <= elapsed < config.EARLY_IN_POLICY_DAYS:
            signals.append(FraudSignal(
                code="early_in_policy", weight=0.10, evidence_ids=[incident.evidence_id, period.evidence_id],
                text=f"Le sinistre est daté du {incident_date} et la police prend effet le {start}.",
            ))

    declarations = [
        (evidence.evidence_id, declared_at) for evidence in store.evidences
        if (declared_at := _date(evidence.attributes.get("declared_at"))) is not None
    ]
    if len({declared_at for _, declared_at in declarations}) == 1:
        declaration_id, declared_at = declarations[0]
        delay = (declared_at - incident_date).days
        if delay > config.LATE_DECLARATION_DAYS:
            signals.append(FraudSignal(
                code="late_declaration", weight=0.10,
                evidence_ids=list(dict.fromkeys((incident.evidence_id, declaration_id))),
                text=f"La déclaration est datée de {delay} jours après la date du sinistre.",
            ))
    return signals


def score(store: EvidenceStore, checks: Iterable[Check]) -> tuple[float, Risk, list[FraudSignal]]:
    """Return risk indicators and record their score and text on the store."""
    comparisons: dict[str, FraudSignal] = {}
    missing_evidence = False
    known_ids = store.ids()
    for check in checks:
        if check.passed:
            continue
        if check.code in _REQUIRED_CHECKS:
            missing_evidence = True
        if check.code not in _COMPARISONS or check.code in comparisons:
            continue
        if not check.evidence_ids or not known_ids.issuperset(check.evidence_ids):
            continue
        weight, text = _COMPARISONS[check.code]
        comparisons[check.code] = FraudSignal(
            code=check.code, weight=weight, evidence_ids=check.evidence_ids, text=text,
        )

    signals = [*comparisons.values(), *_reuse_signals(store), *_timing_signals(store)]
    value = round(1.0 - prod(1 - signal.weight for signal in signals), 2)
    risk: Risk = "low"
    if missing_evidence:
        risk = "unknown"
    elif value >= config.FRAUD_REVIEW_THRESHOLD:
        risk = "high"
    elif value >= config.FRAUD_MEDIUM_THRESHOLD:
        risk = "medium"

    store.fraud = FraudBlock(score=value, signals=[signal.text for signal in signals])
    return value, risk, signals
