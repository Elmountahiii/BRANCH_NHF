import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from vericlaim import config
from vericlaim.contract.citations import extract_citations, validate_citations
from vericlaim.contract.clauses import load_clauses
from vericlaim.models import CoverageDecision, ErrorState, EvidenceStore, Route
from vericlaim.reasoning import arbiter
from vericlaim.reasoning.arbiter import decide
from vericlaim.reasoning.consistency import audit
from vericlaim.reasoning.coverage_rules import apply_rules
from vericlaim.reasoning.fraud import score

INCIDENT_DATE = "ev-form-incident-date"
DEDUCTIBLE = "ev-policy-deductible"
ESTIMATE_AMOUNT = "ev-pdf-estimate-amount"
ESTIMATE_DATE = "ev-pdf-estimate-date"
EXPECTED = json.loads((config.SYNTHETIC_DIR / "expected-results.json").read_text(encoding="utf-8"))


def load_store(case: str) -> EvidenceStore:
    return EvidenceStore.model_validate_json((config.FIXTURES_DIR / f"{case}.json").read_bytes())


@pytest.fixture(scope="module")
def clauses():
    return load_clauses()


@pytest.fixture(autouse=True)
def disable_llm(monkeypatch):
    monkeypatch.setattr(config, "LLM_MODEL", "")


@pytest.mark.parametrize("expected", EXPECTED, ids=lambda case: case["claim_id"])
def test_golden_decisions(expected, clauses):
    store = load_store(expected["claim_id"])
    result = decide(store, clauses)

    assert result.coverage_decision == expected["coverage_decision"]
    assert result.route == expected["route"]
    assert result.fraud_risk == expected["fraud_risk"]
    assert set(expected["required_citations"]) <= set(result.citations)
    assert validate_citations(result.citations, store, clauses) == []
    assert set(extract_citations(result.explanation)) == set(result.citations)
    assert result.trace.llm_calls == 0

    if result.coverage_decision == CoverageDecision.covered:
        assert result.eligible_amount_eur == 1550
        assert {ESTIMATE_AMOUNT, DEDUCTIBLE} <= set(result.citations)
        assert result.confidence == pytest.approx(0.90)
    else:
        assert result.eligible_amount_eur is None
    if store.claim_id == "CLM-SYN-002":
        assert result.missing_evidence == ["repair_estimate"]
        assert [signal.code for signal in result.fraud_signals] == ["damage_not_visible"]
        assert "devis de réparation" in result.explanation
    elif store.claim_id == "CLM-SYN-003":
        assert result.fraud_score == 0.61
        assert all(set(signal.evidence_ids) <= set(result.citations) for signal in result.fraud_signals)
    elif store.claim_id == "CLM-SYN-004":
        assert result.missing_evidence == ["damage_image"]
        assert result.fraud_score == 0.0
        assert result.fraud_signals == []


@pytest.mark.parametrize(("change", "coverage", "route", "clause_ids"), [
    ("missing_policy", CoverageDecision.undetermined, Route.human_review, []),
    ("invalid_deductible", CoverageDecision.undetermined, Route.human_review, []),
    ("outside_period", CoverageDecision.not_covered, Route.automatic, ["C-01"]),
    ("exclusion", CoverageDecision.not_covered, Route.automatic, ["C-02"]),
])
def test_first_three_rules_skip_scoring(change, coverage, route, clause_ids, clauses, monkeypatch):
    store = load_store("CLM-SYN-004")
    store.fraud.score = 0.9
    store.fraud.signals = ["Old score"]
    if change == "missing_policy":
        store.evidences.remove(store.get("ev-policy-coverage"))
    elif change == "invalid_deductible":
        store.get(DEDUCTIBLE).attributes["deductible_eur"] = -1
    elif change == "outside_period":
        store.get("ev-form-incident-type").attributes["incident_type"] = "collision"
        store.get(INCIDENT_DATE).attributes["incident_date"] = "2027-01-01"
    scoring = Mock(side_effect=AssertionError("Scoring should be skipped"))
    monkeypatch.setattr(arbiter, "score", scoring)

    result = decide(store, clauses)
    scoring.assert_not_called()
    assert (result.coverage_decision, result.route) == (coverage, route)
    assert [citation for citation in result.citations if citation.startswith("C-")] == clause_ids
    assert result.error_states == ([ErrorState.invalid_input] if not clause_ids else [])
    assert store.fraud.score == 0.0
    assert store.fraud.signals == []


@pytest.mark.parametrize("day", ["2026-01-01", "2026-12-31"])
def test_policy_period_includes_endpoints(day, clauses):
    store = load_store("CLM-SYN-001")
    store.get(INCIDENT_DATE).attributes["incident_date"] = day
    store.get(ESTIMATE_DATE).attributes["estimate_date"] = day
    result = decide(store, clauses)
    assert result.coverage_decision == CoverageDecision.covered


def test_material_inconsistency_routes_to_review_below_score_threshold(clauses):
    store = load_store("CLM-SYN-001")
    store.get("ev-pdf-estimate-zone").attributes["zone"] = "moteur"
    result = decide(store, clauses)
    assert result.route == Route.fraud_review
    assert result.fraud_score == 0.15
    assert "ev-pdf-estimate-zone" in result.citations


def test_covered_decision_cites_evidence_used_for_its_risk_score(clauses):
    store = load_store("CLM-SYN-001")
    store.get("ev-form-description").attributes.pop("zone")
    store.get("ev-pdf-estimate-zone").attributes["declared_at"] = "2026-12-03"
    result = decide(store, clauses)
    assert result.coverage_decision == CoverageDecision.covered
    assert [signal.code for signal in result.fraud_signals] == ["late_declaration"]
    assert "ev-pdf-estimate-zone" in result.citations


@pytest.mark.parametrize(("confidence", "route"), [(0.60, Route.human_review), (0.70, Route.automatic)])
def test_confidence_of_corroborating_record_controls_rule_six(confidence, route, clauses):
    store = load_store("CLM-SYN-001")
    store.get(ESTIMATE_DATE).confidence = confidence
    result = decide(store, clauses)
    assert result.route == route
    assert ESTIMATE_DATE in result.citations
    if route == Route.human_review:
        assert result.eligible_amount_eur is None
        assert result.error_states == [ErrorState.low_quality]
        assert result.confidence == pytest.approx(confidence * 0.8)
    else:
        assert result.confidence == confidence


def test_zero_eligible_amount_with_precomputed_score():
    store = load_store("CLM-SYN-001")
    store.get(DEDUCTIBLE).attributes["deductible_eur"] = 2_000
    _, checks = audit(store)
    result = apply_rules(store, checks, score(store, checks))
    assert result.coverage_decision == CoverageDecision.covered
    assert result.eligible_amount_eur == 0.0
    assert {ESTIMATE_AMOUNT, DEDUCTIBLE} <= set(result.citations)


@pytest.mark.parametrize(("case", "absent_clause"), [("CLM-SYN-001", "C-05"), ("CLM-SYN-004", "C-02")])
def test_missing_clause_routes_to_review(case, absent_clause, clauses):
    store = load_store(case)
    supplied = {key: clause for key, clause in clauses.items() if key != absent_clause}
    result = decide(store, supplied)
    assert (result.coverage_decision, result.route) == (CoverageDecision.undetermined, Route.human_review)
    assert result.eligible_amount_eur is None
    assert result.error_states == [ErrorState.citation_invalid]
    assert validate_citations(result.citations, store, supplied) == []


def test_unrelated_clause_with_expected_id_cannot_ground_exclusion(clauses):
    store = load_store("CLM-SYN-004")
    unrelated = replace(clauses["C-02"], text="Mechanical failure without an insured collision is covered.")
    decision = decide(store, {**clauses, "C-02": unrelated})
    assert (decision.coverage_decision, decision.route) == (CoverageDecision.undetermined, Route.human_review)
    assert decision.error_states == [ErrorState.citation_invalid]
    assert "C-02" not in decision.citations
    assert store.get("ev-policy-coverage").attributes["clause_retrieval"] == {
        "retrieved_clause_ids": ["C-02"], "applied_clause_ids": [],
    }


def test_theft_without_applicable_clause_is_referred(clauses):
    store = load_store("CLM-SYN-003")
    store.get("ev-form-incident-type").attributes["incident_type"] = "theft"
    decision = decide(store, clauses)
    assert (decision.coverage_decision, decision.route) == (CoverageDecision.undetermined, Route.human_review)
    assert decision.error_states == [ErrorState.citation_invalid]
    assert not any(c.startswith("C-") for c in decision.citations)


def test_in_memory_handoff_and_upstream_issue_messages(clauses, monkeypatch):
    store = load_store("CLM-SYN-004")
    issue = "La photo demandée était indisponible à l'entrée."
    store.consistency.issues.append(issue)
    denied = Mock(side_effect=AssertionError("Decision tried to open a file"))
    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", denied)
        patch.setattr("builtins.open", denied)
        result = decide(store, clauses)
    denied.assert_not_called()
    assert result.coverage_decision == CoverageDecision.not_covered
    assert store.consistency.status == "ambiguous"
    assert issue in store.consistency.issues


def mock_completions(monkeypatch, *texts):
    responses = iter(texts)

    def complete(_prompt, schema):
        text = next(responses)
        return (schema(explanation=text) if text is not None else None), {"calls": 1, "tokens": 13, "ms": 7}

    completion = Mock(side_effect=complete)
    monkeypatch.setattr(config, "LLM_MODEL", "ollama/test")
    monkeypatch.setattr(arbiter.llm, "complete_json", completion)
    return completion


@pytest.mark.parametrize("first", [None, "Une référence inconnue [ev-made-up]."])
def test_llm_accepts_supported_explanation(first, clauses, monkeypatch):
    text = "Le devis de réparation est nécessaire à l'examen de ce dossier [C-03]."
    completion = mock_completions(monkeypatch, *([text] if first is None else [first, text]))
    result = decide(load_store("CLM-SYN-002"), clauses)
    attempts = 1 if first is None else 2
    assert result.explanation == text
    assert completion.call_count == result.trace.llm_calls == attempts
    assert result.trace.tokens == 13 * attempts
    assert result.trace.timings_ms["llm_explanation"] == 7 * attempts
    assert result.error_states == (
        [ErrorState.needs_human_review] if first is None
        else [ErrorState.needs_human_review, ErrorState.citation_invalid]
    )
    assert result.eligible_amount_eur is None


@pytest.mark.parametrize("invalid", [
    "Consultez [C-03], et [ev-made-up].",
    "Consultez [C-03], et [C-010].",
    "Consultez [C-03], et [C-02].",
    "Consultez uniquement [ev-form-description].",
])
def test_llm_invalid_citations_fall_back_without_changing_rule_result(invalid, clauses, monkeypatch):
    expected = decide(load_store("CLM-SYN-002"), clauses)
    completion = mock_completions(monkeypatch, invalid, invalid)
    result = decide(load_store("CLM-SYN-002"), clauses)
    assert completion.call_count == result.trace.llm_calls == 2
    assert result.trace.tokens == 26
    assert result.trace.timings_ms["llm_explanation"] == 14
    assert result.error_states == [*expected.error_states, ErrorState.citation_invalid]
    assert result.confidence == pytest.approx(expected.confidence * 0.8)
    assert result.model_dump(exclude={"trace", "error_states", "confidence"}) == expected.model_dump(
        exclude={"trace", "error_states", "confidence"},
    )


def test_unavailable_llm_uses_template_and_records_usage(clauses, monkeypatch):
    expected = decide(load_store("CLM-SYN-002"), clauses)
    completion = mock_completions(monkeypatch, None)
    result = decide(load_store("CLM-SYN-002"), clauses)
    completion.assert_called_once()
    assert result.explanation == expected.explanation
    assert result.error_states == expected.error_states
    assert result.trace.llm_calls == 1
    assert result.trace.tokens == 13
    assert result.trace.timings_ms["llm_explanation"] == 7


def test_automatic_payout_wording_is_deterministic(clauses, monkeypatch):
    completion = mock_completions(monkeypatch, "Votre règlement est de 9 999 € [C-01, C-05].")
    decision = decide(load_store("CLM-SYN-001"), clauses)
    completion.assert_not_called()
    assert decision.eligible_amount_eur == 1550
    assert "1\u202f550,00 €" in decision.explanation
    assert "9 999" not in decision.explanation
