"""Checks on a model-written explanation: French only, no internal names, same outcome as the rules."""
import re

from vericlaim.models import CoverageDecision, Decision, Route

_CITATIONS = re.compile(r"[\[(][^\[\]()]*(?:ev-|C-\d)[^\[\]()]*[\])]|\b(?:ev-[\w-]+|C-\d+)")
_INTERNAL = re.compile(
    r"\b[a-z]+(?:_[a-z]+)+\b|\b(?:covered|undetermined|automatic|coverage|route|true|false|null|none)\b", re.I)
# words that French text does not use; one is enough to give away a copied English clause
_ENGLISH = re.compile(r"\b(?:the|is|are|when|and|with|from|of|which|between|claim|damage|policy)\b", re.I)
_RAW_AMOUNT = re.compile(r"\d\.\d{1,2}\s*(?:EUR\b|€)")
_CURRENCY = re.compile(r"€|\b(?:EUR|euros?)\b", re.I)

_BE = r"\b(?:est|sera|a été|a ete)\s+(?:(?:donc|bien|entièrement|totalement)\s+)*"
_ACCEPTED = r"(?:couvert|pris en charge|prise en charge|accepté|approuvé|indemnisé|remboursé)"
_SAYS_COVERED = re.compile(_BE + _ACCEPTED, re.I)
_SAYS_REFUSED = re.compile(
    r"\b(?:n['’]\s*est|ne sera|n['’]a)\s+(?:pas|plus)\s+(?:été\s+)?" + _ACCEPTED
    + r"|\bnon[- ]couvert|\b(?:est|a été|sera)\s+(?:refusé|rejeté|exclu)", re.I)
_SAYS_AUTOMATIC = re.compile(r"\b(?:traitement|traitée?|validée?|approuvée?)\s+(?:est\s+)?automatique", re.I)


def is_clean(text: str, decision: Decision) -> bool:
    prose = _CITATIONS.sub(" ", text)
    if _INTERNAL.search(prose) or _ENGLISH.search(prose) or _RAW_AMOUNT.search(prose):
        return False
    if decision.route != Route.automatic and _CURRENCY.search(prose):
        return False
    coverage = decision.coverage_decision
    if coverage != CoverageDecision.covered and _SAYS_COVERED.search(prose):
        return False
    if coverage != CoverageDecision.not_covered and _SAYS_REFUSED.search(prose):
        return False
    return decision.route == Route.automatic or not _SAYS_AUTOMATIC.search(prose)
