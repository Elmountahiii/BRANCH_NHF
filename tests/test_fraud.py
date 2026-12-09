from datetime import date, timedelta

import pytest

from vericlaim import config
from vericlaim.models import EvidenceStore
from vericlaim.reasoning.consistency import Check, audit
from vericlaim.reasoning.fraud import score

INCIDENT = "ev-form-incident-date"
POLICY_PERIOD = "ev-policy-period"
DESCRIPTION = "ev-form-description"
ESTIMATE_DATE = "ev-pdf-estimate-date"


def load_store(case: str) -> EvidenceStore:
    fixture = config.FIXTURES_DIR / f"CLM-SYN-{case}.json"
    return EvidenceStore.model_validate_json(fixture.read_bytes())


@pytest.mark.parametrize(("case", "value", "risk", "weights"), [
    ("001", 0.0, "low", {}),
    ("002", 0.20, "unknown", {"damage_not_visible": 0.20}),
    ("003", 0.61, "high", {
        "amount_mismatch": 0.35, "estimate_before_incident": 0.30, "severity_mismatch": 0.15,
    }),
])
def test_score_matches_golden_cases(case, value, risk, weights):
    store = load_store(case)
    _, checks = audit(store)
    result, band, signals = score(store, checks)

    assert isinstance(result, float)
    assert (result, band) == (value, risk)
    assert {signal.code: signal.weight for signal in signals} == weights
    failed = {check.code: check.evidence_ids for check in checks if not check.passed}
    assert all(signal.evidence_ids == failed[signal.code] for signal in signals)
    assert all("fraud" not in signal.text.casefold() for signal in signals)
    assert store.fraud.score == result
    assert store.fraud.signals == [signal.text for signal in signals]


@pytest.mark.parametrize(("days", "fires"), [(-1, False), (0, True), (29, True), (30, False)])
def test_early_policy_threshold(days, fires):
    store = load_store("001")
    incident = store.get(INCIDENT)
    period = store.get(POLICY_PERIOD)
    start = date.fromisoformat(period.attributes["effective_from"])
    incident.attributes["incident_date"] = (start + timedelta(days=days)).isoformat()
    _, checks = audit(store)

    result, risk, signals = score(store, checks)
    assert (result, risk) == (0.10 if fires else 0.0, "low")
    assert [signal.code for signal in signals] == (["early_in_policy"] if fires else [])
    if fires:
        assert signals[0].evidence_ids == [INCIDENT, POLICY_PERIOD]


@pytest.mark.parametrize(("declared_at", "fires"), [
    (None, False), ("unreadable date", False), ("2026-12-02", False), ("2026-12-03T10:00:00Z", True),
])
def test_late_declaration_needs_a_traceable_date_over_the_threshold(declared_at, fires):
    store = load_store("001")  # Incident on November 17.
    if declared_at is not None:
        store.get(DESCRIPTION).attributes["declared_at"] = declared_at
    _, checks = audit(store)

    result, risk, signals = score(store, checks)
    assert (result, risk) == (0.10 if fires else 0.0, "low")
    assert [signal.code for signal in signals] == (["late_declaration"] if fires else [])
    if fires:
        assert signals[0].evidence_ids == [INCIDENT, DESCRIPTION]


def test_conflicting_declaration_dates_do_not_establish_lateness():
    store = load_store("001")
    store.get(INCIDENT).attributes["declared_at"] = "2026-11-18"
    store.get(DESCRIPTION).attributes["declared_at"] = "2026-12-03"
    _, checks = audit(store)

    assert score(store, checks) == (0.0, "low", [])


def test_duplicate_and_untraceable_comparison_checks_do_not_add_weight():
    store = load_store("001")
    store.get(ESTIMATE_DATE).attributes["estimate_date"] = "2026-11-16"
    _, checks = audit(store)
    estimate_check = next(check for check in checks if check.code == "estimate_before_incident")
    invalid = Check("zone_mismatch", False, [DESCRIPTION, "ev-image-missing"], "Missing image record")

    result, risk, signals = score(store, [*checks, estimate_check, invalid])
    assert (result, risk) == (0.30, "medium")
    assert [signal.code for signal in signals] == ["estimate_before_incident"]
