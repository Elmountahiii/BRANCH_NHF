import pytest

from vericlaim import config
from vericlaim.models import Evidence, EvidenceStore
from vericlaim.reasoning.consistency import audit

DESCRIPTION = "ev-form-description"
INCIDENT = "ev-form-incident-date"
ESTIMATE_DATE = "ev-pdf-estimate-date"
DECLARED_AMOUNT = "ev-form-declared-amount"
ESTIMATE_AMOUNT = "ev-pdf-estimate-amount"
SIDE_IMAGE = "ev-image-damage-left-side"


def load_store(case: str) -> EvidenceStore:
    fixture = config.FIXTURES_DIR / f"CLM-SYN-{case}.json"
    return EvidenceStore.model_validate_json(fixture.read_bytes())


def evidence(store: EvidenceStore, evidence_id: str) -> Evidence:
    record = store.get(evidence_id)
    assert record is not None
    return record


@pytest.mark.parametrize("case", ["001", "002", "003"])
def test_consistency_matches_golden_status(case):
    store = load_store(case)
    block, checks = audit(store)
    assert block.status == store.consistency.status
    assert all(set(check.evidence_ids) <= store.ids() for check in checks)


def test_missing_image_takes_precedence_in_case_004():
    store = load_store("004")
    block, checks = audit(store)
    # The fixture describes an observed contradiction. B3 gives the missing photo precedence.
    assert store.consistency.status == "inconsistent"
    assert block.status == "ambiguous"
    failed = {check.code for check in checks if not check.passed}
    assert {"missing_image", "zone_mismatch"} <= failed


def test_case_002_retains_one_image_contradiction():
    block, checks = audit(load_store("002"))
    failed = {check.code: check for check in checks if not check.passed}
    assert set(failed) == {"missing_estimate", "damage_not_visible"}
    assert failed["damage_not_visible"].evidence_ids == [DESCRIPTION, "ev-image-damage-front-bumper"]
    assert block.issues == [failed["missing_estimate"].text, failed["damage_not_visible"].text]


def test_case_003_cites_the_three_contradictions():
    _, checks = audit(load_store("003"))
    assert {check.code: check.evidence_ids for check in checks if not check.passed} == {
        "amount_mismatch": [DECLARED_AMOUNT, ESTIMATE_AMOUNT],
        "estimate_before_incident": [ESTIMATE_DATE, INCIDENT],
        "severity_mismatch": [DESCRIPTION, SIDE_IMAGE],
    }


@pytest.mark.parametrize(("amount", "passed"), [(12.12, True), (12.13, False)])
def test_amount_threshold_uses_estimate_as_denominator(amount, passed):
    store = load_store("001")
    evidence(store, ESTIMATE_AMOUNT).attributes["amount_eur"] = 10.10
    evidence(store, DECLARED_AMOUNT).attributes["amount_eur"] = amount
    _, checks = audit(store)
    assert next(check for check in checks if check.code == "amount_mismatch").passed is passed


@pytest.mark.parametrize(("incident_date", "passed"), [
    ("2026-01-01", True), ("2026-12-31", True), ("2027-01-01", False),
])
def test_policy_period_includes_both_endpoints(incident_date, passed):
    store = load_store("001")
    evidence(store, INCIDENT).attributes["incident_date"] = incident_date
    evidence(store, ESTIMATE_DATE).attributes["estimate_date"] = incident_date
    _, checks = audit(store)
    by_code = {check.code: check for check in checks}
    assert by_code["incident_outside_policy_period"].passed is passed
    assert by_code["estimate_before_incident"].passed


@pytest.mark.parametrize("amount", [0, True, float("nan"), "1850"])
def test_unusable_attributes_are_skipped_or_counted_as_missing(amount):
    store = load_store("001")
    evidence(store, INCIDENT).attributes["incident_date"] = "invalid date"
    evidence(store, ESTIMATE_AMOUNT).attributes["amount_eur"] = amount
    evidence(store, DESCRIPTION).attributes["text"] = "  "
    evidence(store, SIDE_IMAGE).attributes["damage_detected"] = "false"
    block, checks = audit(store)
    assert block.status == "ambiguous"
    assert {check.code: check.passed for check in checks} == {
        "missing_description": False, "missing_image": False, "missing_estimate": False,
    }


def test_unknown_zone_and_severity_values_are_skipped():
    store = load_store("001")
    evidence(store, DESCRIPTION).attributes.update(zone={}, severity=[])
    block, checks = audit(store)
    assert block.status == "consistent"
    assert not ({"zone_mismatch", "severity_mismatch"} & {check.code for check in checks})


@pytest.mark.parametrize("include_matching_photo", [True, False])
def test_unrelated_photo_only_flags_zone_when_no_photo_agrees(include_matching_photo):
    store = load_store("001")
    evidence(store, DESCRIPTION).attributes["severity"] = "moderate"
    unrelated = Evidence(
        evidence_id="ev-image-engine", source_type="image", claim="Engine photo", confidence=0.9,
        attributes={"damage_detected": True, "zone": "moteur", "severity": "severe"},
    )
    if not include_matching_photo:
        store.evidences.remove(evidence(store, SIDE_IMAGE))
    store.evidences.insert(0, unrelated)

    block, checks = audit(store)
    assert block.status == ("consistent" if include_matching_photo else "inconsistent")
    zone_check = next(check for check in checks if check.code == "zone_mismatch")
    assert zone_check.passed is include_matching_photo
    assert (unrelated.evidence_id in zone_check.evidence_ids) is not include_matching_photo
    assert all(check.passed for check in checks if check.code == "severity_mismatch")
