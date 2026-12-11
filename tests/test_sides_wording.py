import pytest

from vericlaim import config
from vericlaim.contract.clauses import load_clauses
from vericlaim.models import CoverageDecision, EvidenceStore, Route
from vericlaim.reasoning import arbiter
from vericlaim.reasoning.sides import sides_conflict, vehicle_sides
from vericlaim.reasoning.wording import is_clean


def _store() -> EvidenceStore:
    return EvidenceStore.model_validate_json((config.FIXTURES_DIR / "CLM-SYN-001.json").read_bytes())


@pytest.mark.parametrize("text, sides, ends", [
    ("Choc latéral droit : porte avant droite enfoncée, rayures près de l'aile avant.", {"droite"}, {"avant"}),
    ("aile avant gauche et portiere avant gauche", {"gauche"}, {"avant"}),
    ("Choc à l'arrière.", set(), {"arriere"}),
    ("Left front door and rear bumper damaged.", {"gauche"}, {"avant", "arriere"}),
    ("Avant de partir, I left the car and turned right. Puis j'ai tourné à gauche.", set(), set()),
])
def test_vehicle_sides(text, sides, ends):
    assert vehicle_sides(text) == (frozenset(sides), frozenset(ends))


def test_conflict_needs_both_texts_to_disagree():
    assert sides_conflict("porte avant droite", "aile avant gauche")
    assert sides_conflict("pare-chocs avant", "pare-chocs arriere")
    assert not sides_conflict("porte avant droite", "aile avant")
    assert not sides_conflict("porte gauche et aile droite", "aile droite")
    assert sides_conflict("porte avant droite", "avant gauche")


def test_opposite_sides_go_to_human_review(monkeypatch):
    monkeypatch.setattr(config, "LLM_MODEL", "")
    store = _store()
    store.get("ev-form-description").attributes.update(text="Porte avant droite enfoncée.", zone="avant")
    result = arbiter.decide(store, load_clauses())
    assert (result.coverage_decision, result.route) == (CoverageDecision.undetermined, Route.human_review)
    assert result.eligible_amount_eur is None
    assert {"ev-form-description", "ev-pdf-estimate-zone"} <= set(result.citations)
    assert "côté du véhicule" in result.explanation


@pytest.mark.parametrize("text", [
    "Le résultat est en attente (coverage_decision : undetermined) [C-03].",
    "The claim requires review [C-03].",
    "Le sinistre est couvert [C-03].",
    "Un règlement de 9 999 € est prévu [C-03].",
])
def test_unclean_explanation_falls_back_to_template(text, monkeypatch):
    def missing_estimate():
        store = _store()
        store.evidences.remove(store.get("ev-pdf-estimate-amount"))
        return store

    monkeypatch.setattr(config, "LLM_MODEL", "")
    expected = arbiter.decide(missing_estimate(), load_clauses())
    monkeypatch.setattr(config, "LLM_MODEL", "test/model")
    monkeypatch.setattr(arbiter.llm, "complete_json",
                        lambda _p, schema: (schema(explanation=text), {"calls": 1, "tokens": 1, "ms": 1}))
    result = arbiter.decide(missing_estimate(), load_clauses())
    assert result.trace.llm_calls == 2
    assert result.explanation == expected.explanation
    assert (result.error_states, result.confidence) == (expected.error_states, expected.confidence)


def test_clean_text_and_contradiction_on_an_undecided_claim(monkeypatch):
    monkeypatch.setattr(config, "LLM_MODEL", "")
    decision = arbiter.decide(_store(), load_clauses())
    assert is_clean("Le sinistre est couvert [C-01] ; le montant est de 1 550,00 € [C-05].", decision)
    decision.coverage_decision, decision.route = CoverageDecision.undetermined, Route.human_review
    assert not is_clean("Selon la décision, le sinistre est couvert par la police.", decision)
    assert not is_clean("Le dossier suit un traitement automatique.", decision)
    assert is_clean("La police couvre les collisions ; le dossier est transmis pour examen.", decision)
