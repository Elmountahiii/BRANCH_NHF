"""M0 tests: the shared contract and golden fixtures are valid and consistent."""
import json

import jsonschema
import pytest
from pydantic import ValidationError

from vericlaim import config
from vericlaim.models import (Claim, CoverageDecision, Decision, EvidenceStore, Policy, Route,
                              is_registered_evidence_id)

SCHEMA = json.loads(config.SCHEMA_FILE.read_text())
FIXTURES = sorted(config.FIXTURES_DIR.glob("*.json"))
EXPECTED = {e["claim_id"]: e for e in json.loads((config.SYNTHETIC_DIR / "expected-results.json").read_text())}


def test_four_fixtures_exist():
    assert [f.stem for f in FIXTURES] == ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_fixture_matches_official_schema_and_models(path):
    data = json.loads(path.read_text())
    jsonschema.validate(data, SCHEMA)
    store = EvidenceStore.model_validate(data)
    assert all(is_registered_evidence_id(i) for i in store.ids())


def test_sample_claim_expected_store_is_valid():
    data = json.loads((config.DATA_DIR / "sample-claim" / "expected-evidence-store.json").read_text())
    jsonschema.validate(data, SCHEMA)
    EvidenceStore.model_validate(data)


def test_synthetic_claims_and_policies_parse():
    claims = [Claim.model_validate(c) for c in json.loads((config.SYNTHETIC_DIR / "claims.json").read_text())]
    policies = {p["policy_id"] for p in json.loads((config.SYNTHETIC_DIR / "policies.json").read_text())}
    Policy.model_validate(json.loads((config.SYNTHETIC_DIR / "policies.json").read_text())[0])
    assert all(c.policy_id in policies for c in claims)


def test_duplicate_evidence_id_rejected():
    e = {"evidence_id": "ev-form-incident-date", "source_type": "form", "claim": "x", "confidence": 1}
    with pytest.raises(ValidationError):
        EvidenceStore(claim_id="X", evidences=[e, e])


def test_bad_evidence_id_rejected():
    with pytest.raises(ValidationError):
        EvidenceStore(claim_id="X", evidences=[{"evidence_id": "Form_Date", "source_type": "form", "claim": "x", "confidence": 1}])


@pytest.mark.parametrize("decision,route,label", [
    ("covered", "automatic", "COVERED"),
    ("not_covered", "automatic", "NOT_COVERED"),
    ("undetermined", "human_review", "HUMAN_REVIEW"),
    ("undetermined", "fraud_review", "HUMAN_REVIEW"),
])
def test_label_mapping(decision, route, label):
    d = Decision(claim_id="X", coverage_decision=decision, route=route, fraud_score=0, fraud_risk="low", confidence=1)
    assert d.label == label
    assert d.to_output()["needs_human_review"] == (route != "automatic")


def test_expected_results_fit_decision_enums():
    for e in EXPECTED.values():
        CoverageDecision(e["coverage_decision"])
        Route(e["route"])
