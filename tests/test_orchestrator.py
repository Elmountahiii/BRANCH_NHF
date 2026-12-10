import asyncio
import json

import pytest

from vericlaim import config, orchestrator, store
from vericlaim.agents import document_agent
from vericlaim.models import Decision, ErrorState, Evidence

CASES = ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]
EXPECTED = json.loads((config.SYNTHETIC_DIR / "expected-results.json").read_text(encoding="utf-8"))
SKIP_ATTRS = {"text", "backend"}  # free text / backend differ by design (fixtures are manual)


def _fixture(claim_id: str) -> dict:
    return json.loads((config.FIXTURES_DIR / f"{claim_id}.json").read_text(encoding="utf-8"))


def _field_pairs(evidences) -> dict[tuple[str, str], object]:
    return {(e["evidence_id"], k): v for e in evidences for k, v in e["attributes"].items()
            if k not in SKIP_ATTRS}


@pytest.fixture(autouse=True)
def _no_llm(monkeypatch):
    monkeypatch.setattr(config, "LLM_MODEL", "")
    monkeypatch.setattr(config, "VLM_MODEL", "")


@pytest.mark.parametrize("expected", EXPECTED, ids=lambda case: case["claim_id"])
def test_synthetic_decisions(expected):
    decision, evidence_store = orchestrator.process_full(expected["claim_id"])

    assert decision.claim_id == expected["claim_id"]
    assert decision.coverage_decision == expected["coverage_decision"], decision.error_states
    assert decision.route == expected["route"]
    assert decision.fraud_risk == expected["fraud_risk"]
    assert set(expected["required_citations"]) <= set(decision.citations)
    if decision.claim_id == "CLM-SYN-001":
        assert decision.eligible_amount_eur == 1550
        assert {"ev-pdf-estimate-amount", "ev-policy-deductible"} <= set(decision.citations)
        image = evidence_store.get("ev-image-damage-left-side")
        assert image.source_ref == "damage-left-side.svg"
        assert image.attributes["backend"] == "manual"
        assert image.confidence == config.REVIEWED_DEMO_IMAGE_CONFIDENCE


@pytest.mark.parametrize("claim_id", CASES)
def test_store_matches_fixture(claim_id):
    c = asyncio.run(orchestrator.collect(claim_id))
    got = c.store.model_dump(mode="json", exclude_none=True)
    want = _fixture(claim_id)
    assert {e["evidence_id"] for e in got["evidences"]} == {e["evidence_id"] for e in want["evidences"]}
    want_fields, got_fields = _field_pairs(want["evidences"]), _field_pairs(got["evidences"])
    hits = sum(1 for k, v in want_fields.items() if got_fields.get(k) == v)
    rate = hits / len(want_fields)
    print(f"{claim_id}: field exact-match {hits}/{len(want_fields)} = {rate:.0%}")
    assert rate == 1.0, {k: (v, got_fields.get(k)) for k, v in want_fields.items() if got_fields.get(k) != v}
    # missing attachments become issues exactly where the fixture reports them
    for issue in want["consistency"]["issues"]:
        if issue.startswith("missing"):
            assert issue in got["consistency"]["issues"]
    store.validate_schema(c.store)


def test_decision_always_returned_and_written(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RESULTS_DIR", tmp_path)
    d = orchestrator.process("CLM-SYN-001")
    assert isinstance(d, Decision)
    assert {"load", "validate", "agents", "store", "decide"} <= set(d.trace.timings_ms)
    out = orchestrator.write_result(d)
    assert json.loads(out.read_text(encoding="utf-8"))["claim_id"] == "CLM-SYN-001"


def test_crashing_agent_still_yields_decision(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("agent crashed")
    monkeypatch.setattr(document_agent, "run", boom)
    d = orchestrator.process("CLM-SYN-001")
    assert isinstance(d, Decision)
    assert ErrorState.extraction_failed in d.error_states
    assert d.route.value != "automatic" or d.error_states  # never a silent success


def test_unknown_claim_still_yields_decision():
    d = orchestrator.process("CLM-DOES-NOT-EXIST")
    assert isinstance(d, Decision)
    assert ErrorState.invalid_input in d.error_states


def test_folder_input():
    d = orchestrator.process(config.DATA_DIR / "sample-claim")
    assert isinstance(d, Decision) and d.claim_id


def test_store_build_drops_duplicates():
    ev = Evidence(evidence_id="ev-form-incident-date", source_type="form", claim="x", confidence=1.0)
    s = store.build("C", [ev, ev], [])
    assert len(s.evidences) == 1 and s.consistency.status == "ambiguous"
