import pytest

from vericlaim.contract.clauses import Clause, load_clauses
from vericlaim.models import CoverageDecision, Decision, Route
from vericlaim.reasoning.letter import draft


@pytest.fixture(scope="module")
def clauses():
    return load_clauses()


def make_decision(coverage, route, *, amount=None, citations=()):
    return Decision(
        claim_id="CLM-SYN-001", coverage_decision=coverage, route=route,
        fraud_score=0, fraud_risk="low", confidence=1, eligible_amount_eur=amount,
        citations=list(citations),
    )


@pytest.mark.parametrize(("amount", "formatted"), [(1550, "1\u202f550,00 €"), (0, "0,00 €")])
def test_acceptance_states_eligible_amount_after_deductible(amount, formatted, clauses):
    decision = make_decision(
        CoverageDecision.covered, Route.automatic, amount=amount,
        citations=("C-01", "C-05", "ev-policy-deductible", "C-09"),
    )
    result = draft(decision, clauses)

    assert result.splitlines()[0] == "PROJET - NON CONTRACTUEL"
    assert "Votre sinistre est couvert." in result
    assert f"après déduction de la franchise est de {formatted}" in result
    assert "C-01" in result and "C-05" in result
    assert "ev-policy-deductible" not in result and "C-09" not in result


@pytest.mark.parametrize("citation", ["C-01", "C-02"])
def test_decline_quotes_the_supplied_policy_title(citation, clauses):
    policy = {**clauses, citation: Clause(citation, "Titre fourni par la police", clauses[citation].text)}
    decision = make_decision(CoverageDecision.not_covered, Route.automatic, citations=(citation,))
    result = draft(decision, policy)

    assert result.splitlines()[0] == "PROJET - NON CONTRACTUEL"
    assert "Votre sinistre ne relève pas des garanties applicables." in result
    assert f"{citation} « Titre fourni par la police »" in result


@pytest.mark.parametrize("route", [Route.human_review, Route.fraud_review])
def test_review_letters_are_neutral(route, clauses):
    decision = make_decision(CoverageDecision.undetermined, route, citations=("C-04",))
    decision.explanation = "Signal interne de fraude."
    result = draft(decision, clauses)

    assert result.splitlines()[0] == "PROJET - NON CONTRACTUEL"
    assert "Votre dossier a été transmis pour examen." in result
    assert "fraude" not in result.casefold()


def test_acceptance_does_not_invent_an_unavailable_amount(clauses):
    decision = make_decision(CoverageDecision.covered, Route.automatic, citations=("C-05",))
    result = draft(decision, clauses)
    assert "Votre sinistre est couvert." in result
    assert "reste à confirmer" in result
    assert "€" not in result
