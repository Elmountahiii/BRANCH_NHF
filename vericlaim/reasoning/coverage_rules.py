"""Apply the synthetic policy's decision rules in priority order."""
from collections.abc import Callable, Iterable
from decimal import Decimal
from math import isfinite

from vericlaim import config
from vericlaim.models import CoverageDecision, Decision, ErrorState, EvidenceStore, FraudSignal, Route
from vericlaim.reasoning.consistency import Check
from vericlaim.reasoning.fraud import Risk

FraudResult = tuple[float, Risk, list[FraudSignal]]

_INCIDENT_DATE = "ev-form-incident-date"
_INCIDENT_TYPE = "ev-form-incident-type"
_DECLARED_AMOUNT = "ev-form-declared-amount"
_POLICY_PERIOD = "ev-policy-period"
_COVERAGE = "ev-policy-coverage"
_DEDUCTIBLE = "ev-policy-deductible"
_ESTIMATE_AMOUNT = "ev-pdf-estimate-amount"

_REQUIRED_EVIDENCE = {
    "missing_description": "incident_description",
    "missing_image": "damage_image",
    "missing_estimate": "repair_estimate",
}


def _money(value: object) -> Decimal | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    amount = Decimal(value) if isinstance(value, int) else Decimal(str(value))
    return amount if amount.is_finite() and amount >= 0 and isfinite(float(amount)) else None


def apply_rules(
    store: EvidenceStore, checks: Iterable[Check], fraud: FraudResult | Callable[[], FraudResult],
) -> Decision:
    """Choose the first matching rule, evaluating deferred risk only when needed."""
    records = {evidence.evidence_id: evidence for evidence in store.evidences}
    checks = list(checks)

    def attribute(evidence_id: str, name: str) -> object:
        record = records.get(evidence_id)
        return record.attributes.get(name) if record is not None else None

    estimate = _money(attribute(_ESTIMATE_AMOUNT, "amount_eur"))
    conflicting_estimates = next((check for check in checks if check.code == "conflicting_estimates"), None)
    missing_codes = {check.code for check in checks if not check.passed}
    if (estimate is None or estimate == 0) and not (
        conflicting_estimates and _ESTIMATE_AMOUNT in conflicting_estimates.evidence_ids
    ):
        missing_codes.add("missing_estimate")
    missing = [label for code, label in _REQUIRED_EVIDENCE.items() if code in missing_codes]
    fraud_result: FraudResult = (0.0, "unknown", [])

    def finish(
        coverage: CoverageDecision, route: Route, evidence_ids: Iterable[str], *,
        clauses: tuple[str, ...] = (), error: ErrorState | None = None, amount: float | None = None,
    ) -> Decision:
        cited = list(dict.fromkeys(evidence_id for evidence_id in evidence_ids if evidence_id in records))
        confidence = min((records[evidence_id].confidence for evidence_id in cited), default=0.0)
        errors = [error] if error is not None else []
        return Decision(
            claim_id=store.claim_id, coverage_decision=coverage, route=route,
            fraud_score=fraud_result[0], fraud_risk=fraud_result[1], fraud_signals=fraud_result[2],
            eligible_amount_eur=amount, citations=[*clauses, *cited], missing_evidence=missing,
            confidence=confidence * 0.8 ** len(errors), error_states=errors,
        )

    period = next((check for check in checks if check.code == "incident_outside_policy_period"), None)
    incident_type = attribute(_INCIDENT_TYPE, "incident_type")
    coverage = attribute(_COVERAGE, "coverage")
    declared = _money(attribute(_DECLARED_AMOUNT, "amount_eur"))
    deductible = _money(attribute(_DEDUCTIBLE, "deductible_eur"))

    invalid = []
    if period is None:
        invalid.extend((_INCIDENT_DATE, _POLICY_PERIOD))
    if not isinstance(incident_type, str) or not incident_type.strip():
        invalid.append(_INCIDENT_TYPE)
    if not isinstance(coverage, list) or not all(isinstance(item, str) and item.strip() for item in coverage):
        invalid.append(_COVERAGE)
    if declared is None or declared == 0:
        invalid.append(_DECLARED_AMOUNT)
    if deductible is None:
        invalid.append(_DEDUCTIBLE)
    if invalid or not store.claim_id.strip():
        return finish(CoverageDecision.undetermined, Route.human_review, invalid, error=ErrorState.invalid_input)

    kind = incident_type.strip().casefold()
    if kind == "collision" and not period.passed:
        fraud_result = (0.0, "low", [])
        return finish(CoverageDecision.not_covered, Route.automatic, period.evidence_ids, clauses=("C-01",))

    if kind == "mechanical_failure":
        fraud_result = (0.0, "low", [])
        return finish(
            CoverageDecision.not_covered, Route.automatic, [_INCIDENT_TYPE, _COVERAGE], clauses=("C-02",),
        )

    if kind != "collision" or "collision_damage" not in {item.strip().casefold() for item in coverage}:
        return finish(
            CoverageDecision.undetermined, Route.human_review, [_INCIDENT_TYPE, _COVERAGE],
            error=ErrorState.citation_invalid,
        )

    if conflicting_estimates is not None:
        used = [*conflicting_estimates.evidence_ids]
        used.extend(evidence_id for check in checks if check.code in _REQUIRED_EVIDENCE and check.passed
                    for evidence_id in check.evidence_ids)
        return finish(CoverageDecision.undetermined, Route.human_review, used, error=ErrorState.needs_human_review)

    fraud_result = fraud() if callable(fraud) else fraud
    used = [*period.evidence_ids, _INCIDENT_TYPE, _COVERAGE, _DECLARED_AMOUNT, _DEDUCTIBLE]
    used.extend(
        evidence_id for check in checks if check.code in _REQUIRED_EVIDENCE and check.passed
        for evidence_id in check.evidence_ids
    )
    used.extend(evidence_id for signal in fraud_result[2] for evidence_id in signal.evidence_ids)
    if missing:
        fraud_result = (fraud_result[0], "unknown", fraud_result[2])
        return finish(
            CoverageDecision.undetermined, Route.human_review, used,
            clauses=("C-03",), error=ErrorState.needs_human_review,
        )

    failed = [check for check in checks if not check.passed and check.code not in _REQUIRED_EVIDENCE]
    contradictions = [check for check in failed if check.code != "side_conflict"]
    if fraud_result[0] >= config.FRAUD_REVIEW_THRESHOLD or contradictions:
        used.extend(evidence_id for check in contradictions for evidence_id in check.evidence_ids)
        return finish(
            CoverageDecision.undetermined, Route.fraud_review, used,
            clauses=("C-01", "C-04"), error=ErrorState.needs_human_review,
        )

    if failed:  # only a left/right or front/rear conflict is left: a person decides which is right
        used.extend(evidence_id for check in failed for evidence_id in check.evidence_ids)
        return finish(CoverageDecision.undetermined, Route.human_review, used, error=ErrorState.needs_human_review)

    used.append(_ESTIMATE_AMOUNT)
    used.extend(evidence_id for check in checks if check.passed for evidence_id in check.evidence_ids)
    if any(records[evidence_id].confidence < config.LOW_CONFIDENCE_THRESHOLD for evidence_id in used
           if evidence_id in records):
        return finish(CoverageDecision.undetermined, Route.human_review, used, error=ErrorState.low_quality)

    photos = [e for e in records.values() if isinstance(e.attributes.get("damage_detected"), bool)
              and e.source_type == "image"]
    if kind in config.DAMAGE_PHOTO_REQUIRED_TYPES and not any(e.attributes["damage_detected"] for e in photos):
        used.extend(e.evidence_id for e in photos)
        return finish(CoverageDecision.undetermined, Route.human_review, used, error=ErrorState.needs_human_review)

    amount = float(max(0, estimate - deductible))
    return finish(
        CoverageDecision.covered, Route.automatic, used, clauses=("C-01", "C-05"), amount=amount,
    )
