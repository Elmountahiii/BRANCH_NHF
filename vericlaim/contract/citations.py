"""Validate decision citations against the claim and policy."""
import re
from collections.abc import Iterable, Mapping

from vericlaim.contract.clauses import Clause, load_clauses
from vericlaim.models import CoverageDecision, Decision, EvidenceStore

_CITATION = re.compile(r"(?<![\w-])(?:ev-[a-z0-9-]+|C-[0-9]{2})(?![\w-])")
_CITATION_LIKE = re.compile(r"(?<![\w-])(?:ev-|C-)[\w-]*", re.IGNORECASE)
_AMOUNT_CITATIONS = ("ev-pdf-estimate-amount", "ev-policy-deductible")


def validate_citations(
    citations: Iterable[str], store: EvidenceStore, clauses: Mapping[str, Clause],
) -> list[str]:
    """Return malformed or unknown IDs in input order."""
    evidence_ids = store.ids()
    return [
        citation for citation in citations
        if not _CITATION.fullmatch(citation)
        or citation not in (evidence_ids if citation.startswith("ev-") else clauses)
    ]


def extract_citations(text: str) -> list[str]:
    """Return complete citation tokens, including IDs that may be unknown."""
    return _CITATION.findall(text)


def citation_candidates(text: str) -> list[str]:
    """Find citation-like tokens, including malformed IDs that validation should reject."""
    return _CITATION_LIKE.findall(text)


def check_support(
    decision: Decision, store: EvidenceStore, *, clauses: Mapping[str, Clause] | None = None,
) -> list[str]:
    """Return missing support for the eligible amount or coverage denial."""
    issues = []
    if decision.eligible_amount_eur is not None:
        for citation in _AMOUNT_CITATIONS:
            if citation not in decision.citations:
                issues.append(f"Missing citation: {citation}")
            elif store.get(citation) is None:
                issues.append(f"Cited evidence is missing from the store: {citation}")

    if decision.coverage_decision == CoverageDecision.not_covered:
        clause_ids = [citation for citation in decision.citations if citation.startswith("C-")]
        if clause_ids:
            policy = load_clauses() if clauses is None else clauses
            if validate_citations(clause_ids, store, policy) != clause_ids:
                return issues
        issues.append("A not_covered decision requires a valid policy clause citation")

    return issues
