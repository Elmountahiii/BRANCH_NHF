"""Form agent: claim form + policy -> ev-form-* and ev-policy-* evidence. Deterministic, no LLM."""
from __future__ import annotations

import re
import unicodedata

from vericlaim.models import Claim, Evidence, Policy

# Description hints. Canonical values first, keywords matched on accent-stripped lowercase text.
ZONE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "lateral": ("lateral",),
    "avant": ("avant", "front"),
    "arriere": ("arriere", "rear"),
    "moteur": ("moteur", "engine"),
}
SEVERITY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "severe": ("major", "majeur", "majeurs", "grave"),
    "minor": ("low speed", "faible vitesse", "minor", "mineur"),
}


def _normalize(text: str) -> str:
    stripped = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return stripped.lower()


def _first_match(text: str, table: dict[str, tuple[str, ...]]) -> str | None:
    """Canonical value whose keyword appears earliest in the text."""
    best: tuple[int, str] | None = None
    for value, words in table.items():
        for w in words:
            m = re.search(r"\b" + r"\s+".join(map(re.escape, w.split())) + r"\b", text)
            if m and (best is None or m.start() < best[0]):
                best = (m.start(), value)
    return best[1] if best else None


def description_hints(description: str) -> dict[str, str]:
    """zone / severity found in the description; keys are set only when found."""
    text = _normalize(description)
    hints = {}
    if zone := _first_match(text, ZONE_KEYWORDS):
        hints["zone"] = zone
    if severity := _first_match(text, SEVERITY_KEYWORDS):
        hints["severity"] = severity
    return hints


def _num(x: float) -> int | float:
    return int(x) if float(x).is_integer() else x


def _ev(evidence_id: str, source_type: str, ref: str | None, field: str,
        claim: str, attributes: dict) -> Evidence:
    return Evidence(evidence_id=evidence_id, source_type=source_type,
                    source_ref=f"{ref}{field}" if ref else None,
                    claim=claim, confidence=1.0, attributes=attributes)


def run(claim: Claim | None, policy: Policy | None,
        claim_ref: str | None, policy_ref: str | None) -> list[Evidence]:
    """claim_ref / policy_ref are JSON pointers to the entries (e.g. "claims.json#/0")."""
    out: list[Evidence] = []
    if claim is not None:
        inc = claim.incident
        out.append(_ev("ev-form-incident-date", "form", claim_ref, "/incident/date",
                       f"La date du sinistre declaree est le {inc.date.isoformat()}.",
                       {"incident_date": inc.date.isoformat()}))
        if inc.type.strip():  # absent type is not evidence
            out.append(_ev("ev-form-incident-type", "form", claim_ref, "/incident/type",
                           f"Le type de sinistre declare est {inc.type}.",
                           {"incident_type": inc.type}))
        amount = _num(claim.estimated_amount_eur)
        out.append(_ev("ev-form-declared-amount", "form", claim_ref, "/estimated_amount_eur",
                       f"Le montant declare est {amount} EUR.", {"amount_eur": amount}))
        out.append(_ev("ev-form-description", "form", claim_ref, "/incident/description",
                       f"Description declaree : {inc.description}",
                       {"text": inc.description, **description_hints(inc.description)}))
    if policy is not None:
        out.append(_ev("ev-policy-coverage", "contract", policy_ref, "/coverage",
                       f"La police {policy.policy_id} couvre : {', '.join(policy.coverage)}.",
                       {"coverage": list(policy.coverage), "product": policy.product}))
        start, end = policy.effective_from.isoformat(), policy.effective_to.isoformat()
        out.append(_ev("ev-policy-period", "contract", policy_ref, "/effective_from",
                       f"La police est valide du {start} au {end}.",
                       {"effective_from": start, "effective_to": end}))
        deductible = _num(policy.deductible_eur)
        out.append(_ev("ev-policy-deductible", "contract", policy_ref, "/deductible_eur",
                       f"La franchise est de {deductible} EUR.", {"deductible_eur": deductible}))
    return out
