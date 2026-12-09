"""Render a French letter from an in-memory decision and its policy clauses."""
from collections.abc import Mapping
from math import isfinite

from vericlaim.contract.clauses import Clause
from vericlaim.models import CoverageDecision, Decision, Route


def draft(decision: Decision, clauses: Mapping[str, Clause]) -> str:
    """Return a draft suitable for reviewer approval."""
    body = "Votre dossier a été transmis pour examen."
    if decision.route == Route.automatic and decision.coverage_decision != CoverageDecision.undetermined:
        citations = list(dict.fromkeys(citation for citation in decision.citations if citation in clauses))
        if decision.coverage_decision == CoverageDecision.covered:
            amount = decision.eligible_amount_eur
            if amount is not None and isfinite(amount) and amount >= 0:
                formatted = f"{amount:,.2f}".replace(",", "\u202f").replace(".", ",")
                payout = f"Le montant admissible après déduction de la franchise est de {formatted} €."
            else:
                payout = "Le montant admissible après déduction de la franchise reste à confirmer."
            body = f"Votre sinistre est couvert. {payout}"
        else:
            body = "Votre sinistre ne relève pas des garanties applicables."
            citations = [f"{citation} « {clauses[citation].title} »" for citation in citations]
        if citations:
            body += f"\n\nCette décision s’appuie sur les dispositions de la police ({', '.join(citations)})."

    return f"PROJET - NON CONTRACTUEL\n\nMadame, Monsieur,\n\n{body}\n\nCordialement,"
