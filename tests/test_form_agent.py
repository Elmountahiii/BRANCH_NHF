import json

import pytest

from vericlaim.agents.form_agent import description_hints, run
from vericlaim.config import DATA_DIR, FIXTURES_DIR
from vericlaim.ingestion import load_case, load_folder
from vericlaim.models import is_registered_evidence_id

CASES = ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]


def _fixture_form_policy(claim_id):
    data = json.loads((FIXTURES_DIR / f"{claim_id}.json").read_text(encoding="utf-8"))
    return {e["evidence_id"]: e for e in data["evidences"]
            if e["evidence_id"].startswith(("ev-form-", "ev-policy-"))}


@pytest.mark.parametrize("claim_id", CASES)
def test_matches_fixture(claim_id):
    r = load_case(claim_id)
    got = {e.evidence_id: e.model_dump(mode="json") for e in run(r.claim, r.policy, r.claim_ref, r.policy_ref)}
    expected = _fixture_form_policy(claim_id)
    assert got.keys() == expected.keys()
    for eid, exp in expected.items():
        for key in ("attributes", "source_type", "source_ref", "confidence"):
            assert got[eid][key] == exp[key], (eid, key)


@pytest.mark.parametrize("text, hints", [
    ("Lateral impact while parking.", {"zone": "lateral"}),
    ("Front impact at low speed.", {"zone": "avant", "severity": "minor"}),
    ("Choc à l'arrière, dégâts majeurs.", {"zone": "arriere", "severity": "severe"}),
    ("Rear bumper scratched.", {"zone": "arriere"}),
    ("Something happened.", {}),
    ("Confrontation in the parking lot.", {}),  # 'front' inside a word is not a zone
])
def test_description_hints(text, hints):
    assert description_hints(text) == hints


def test_missing_policy_and_blank_type_produce_no_evidence():
    r = load_folder(DATA_DIR / "sample-claim")  # no incident type, policy not in policies.json
    evs = run(r.claim, None, r.claim_ref, None)
    ids = {e.evidence_id for e in evs}
    assert "ev-form-incident-type" not in ids
    assert not any(i.startswith("ev-policy-") for i in ids)
    assert all(is_registered_evidence_id(i) for i in ids)
    assert run(None, None, None, None) == []
