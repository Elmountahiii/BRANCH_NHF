import json
from pathlib import Path

import pytest

from vericlaim.config import DATA_DIR
from vericlaim.ingestion import classify_attachment, load_case, load_folder, validate
from vericlaim.models import ErrorState

CASES = ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]
SAMPLE_DIR = DATA_DIR / "sample-claim"


def _claim(**over):
    base = {
        "claim_id": "CLM-T-001",
        "policy_id": "POL-SYN-AUTO-001",
        "incident": {"date": "2026-11-17", "type": "collision", "description": "Lateral impact."},
        "estimated_amount_eur": 1000,
        "attachments": [],
    }
    base.update(over)
    return base


def _write_claims(tmp_path: Path, *claims) -> Path:
    f = tmp_path / "claims.json"
    f.write_text(json.dumps(list(claims)), encoding="utf-8")
    return f


def _codes(issues, state=None):
    return {i.code for i in issues if state is None or i.state == state}


@pytest.mark.parametrize("claim_id", CASES)
def test_synthetic_cases_load(claim_id):
    r = load_case(claim_id)
    claim, policy, files = r
    assert claim is not None and claim.claim_id == claim_id
    assert policy is not None and policy.policy_id == claim.policy_id
    assert files and all(f.is_file() for f in files)
    assert r.check() == []


def test_sample_folder_maps_to_models():
    r = load_folder(SAMPLE_DIR)
    assert r.claim.claim_id == "CLM-DEMO-001"
    assert r.claim.estimated_amount_eur == 1850
    assert len(r.files) == 4 and all(f.is_file() for f in r.files)
    # sample policy POL-SYN-001 is not in policies.json and has no period -> flagged, not invented
    assert r.policy is None
    assert "unknown_policy" in _codes(r.check(), ErrorState.invalid_input)
    assert "missing_field" in _codes(r.check(), ErrorState.low_quality)  # no incident type


def test_malformed_json(tmp_path):
    f = tmp_path / "claims.json"
    f.write_text("{not json", encoding="utf-8")
    r = load_case("CLM-T-001", claims_file=f)
    assert r.claim is None
    assert "malformed_json" in _codes(r.check(), ErrorState.invalid_input)

    (tmp_path / "claim.json").write_text("[1, 2", encoding="utf-8")
    assert "malformed_json" in _codes(load_folder(tmp_path).check(), ErrorState.invalid_input)


def test_missing_field(tmp_path):
    raw = _claim()
    del raw["policy_id"]
    r = load_case("CLM-T-001", claims_file=_write_claims(tmp_path, raw))
    assert r.claim is None
    assert any(i.code == "missing_field" and i.field == "policy_id"
               and i.state == ErrorState.invalid_input for i in r.check())


def test_non_positive_amount(tmp_path):
    r = load_case("CLM-T-001", claims_file=_write_claims(tmp_path, _claim(estimated_amount_eur=0)))
    assert "invalid_amount" in _codes(r.check(), ErrorState.invalid_input)


def test_unknown_policy(tmp_path):
    r = load_case("CLM-T-001", claims_file=_write_claims(tmp_path, _claim(policy_id="POL-NOPE")))
    assert r.claim is not None and r.policy is None
    assert "unknown_policy" in _codes(validate(*r), ErrorState.invalid_input)


def test_missing_file(tmp_path):
    r = load_case("CLM-T-001", claims_file=_write_claims(tmp_path, _claim(attachments=["nope.svg"])))
    assert "missing_file" in _codes(r.check(), ErrorState.invalid_input)


def test_unsupported_type(tmp_path):
    (tmp_path / "estimate.docx").write_bytes(b"PK\x03\x04")
    r = load_case("CLM-T-001", claims_file=_write_claims(tmp_path, _claim(attachments=["estimate.docx"])))
    assert "unsupported_type" in _codes(r.check(), ErrorState.invalid_input)


def test_claim_not_found_and_missing_source(tmp_path):
    assert "claim_not_found" in _codes(load_case("CLM-NOPE").check())
    assert "source_missing" in _codes(load_case("CLM-T-001", claims_file=tmp_path / "x.json").check())


def test_folder_rejects_paths_outside_folder(tmp_path):
    (tmp_path / "claim.json").write_text(json.dumps(_claim(attachments=["../../etc/passwd"])))
    r = load_folder(tmp_path)
    assert r.files == []
    assert "unsafe_path" in _codes(r.check(), ErrorState.invalid_input)


def test_classify_attachment(tmp_path):
    assert classify_attachment(SAMPLE_DIR / "damage-left-side.svg") == "image"
    assert classify_attachment(SAMPLE_DIR / "repair-estimate.txt") == "estimate"
    notes = tmp_path / "notes.txt"
    notes.write_text("shopping list: milk, bread", encoding="utf-8")
    assert classify_attachment(notes) == "unknown"
    fake_pdf = tmp_path / "devis.pdf"
    fake_pdf.write_text("Devis montant total 100 EUR", encoding="utf-8")  # no %PDF header
    assert classify_attachment(fake_pdf) == "unknown"
    assert classify_attachment(tmp_path / "x.json") == "unknown"


def test_low_quality_documents(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_bytes(b"")
    notes = tmp_path / "notes.txt"
    notes.write_text("shopping list: milk, bread", encoding="utf-8")
    issues = validate(None, None, [empty, notes])
    assert {"empty_file", "unrecognized_document"} <= _codes(issues, ErrorState.low_quality)
