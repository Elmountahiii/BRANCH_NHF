import pytest

from vericlaim import config
from vericlaim.contract import citations
from vericlaim.contract.citations import check_support, extract_citations, validate_citations
from vericlaim.contract.clauses import load_clauses
from vericlaim.models import CoverageDecision, Decision, EvidenceStore, Route

ESTIMATE = "ev-pdf-estimate-amount"
DEDUCTIBLE = "ev-policy-deductible"


def load_store(case):
    fixture = config.FIXTURES_DIR / f"CLM-SYN-{case}.json"
    return EvidenceStore.model_validate_json(fixture.read_bytes())


def make_decision(store, references, *, amount=None, coverage=CoverageDecision.covered):
    return Decision(
        claim_id=store.claim_id,
        coverage_decision=coverage,
        route=Route.automatic,
        fraud_score=0,
        fraud_risk="low",
        eligible_amount_eur=amount,
        citations=references,
        confidence=1,
    )


def test_validate_citations_reports_malformed_and_unknown_ids():
    store = load_store("001")
    clauses = load_clauses()
    assert validate_citations([ESTIMATE, DEDUCTIBLE, "C-01"], store, clauses) == []

    invalid = ["ev-made-up", "C-09", "ev-", " C-01", "C-010"]
    assert validate_citations(["C-01", *invalid, ESTIMATE], store, clauses) == invalid


def test_extract_citations_preserves_complete_tokens():
    text = (
        "Selon [C-01] (ev-form-incident-date), voir aussi C-09 et ev-made-up. "
        "Ignorer C-010, C-01-extra, xev-form-incident-date et ev-made_up."
    )
    extracted = extract_citations(text)
    assert extracted == ["C-01", "ev-form-incident-date", "C-09", "ev-made-up"]
    assert validate_citations(extracted, load_store("001"), load_clauses()) == ["C-09", "ev-made-up"]
    assert extract_citations("Voir C-010.") == []


@pytest.mark.parametrize("amount", [1550, 0])
def test_eligible_amount_with_both_citations_is_supported(amount):
    store = load_store("001")
    decision = make_decision(store, [ESTIMATE, DEDUCTIBLE], amount=amount)
    assert check_support(decision, store) == []


@pytest.mark.parametrize(("amount", "present", "missing"), [
    (1550, ESTIMATE, DEDUCTIBLE),
    (0, DEDUCTIBLE, ESTIMATE),
])
def test_eligible_amount_requires_both_citations(amount, present, missing):
    store = load_store("001")
    decision = make_decision(store, [present], amount=amount)
    assert check_support(decision, store) == [f"Missing citation: {missing}"]


def test_eligible_amount_requires_cited_evidence_in_store():
    store = load_store("002")
    decision = make_decision(store, [ESTIMATE, DEDUCTIBLE], amount=1550)
    assert check_support(decision, store) == [f"Cited evidence is missing from the store: {ESTIMATE}"]


@pytest.mark.parametrize(("references", "supported"), [
    (["C-02"], True),
    (["C-09", "C-02"], True),
    (["ev-form-incident-type"], False),
    (["C-09"], False),
    (["C-010"], False),
])
def test_declined_decision_requires_a_valid_policy_clause(references, supported):
    store = load_store("004")
    decision = make_decision(store, references, coverage=CoverageDecision.not_covered)
    issues = check_support(decision, store)
    if supported:
        assert issues == []
    else:
        assert issues == ["A not_covered decision requires a valid policy clause citation"]


def test_preloaded_clauses_bypass_policy_loader(monkeypatch):
    store = load_store("004")
    decision = make_decision(store, ["C-02"], coverage=CoverageDecision.not_covered)
    clauses = load_clauses()

    def unexpected_load():
        pytest.fail("check_support tried to load the policy")

    monkeypatch.setattr(citations, "load_clauses", unexpected_load)
    assert check_support(decision, store, clauses=clauses) == []
    assert check_support(decision, store, clauses={})
