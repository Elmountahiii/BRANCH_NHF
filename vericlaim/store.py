"""Assemble the EvidenceStore: unique ids, official JSON schema check, missing items as issues."""
from __future__ import annotations

import json
from functools import lru_cache

import jsonschema

from vericlaim import config
from vericlaim.models import ConsistencyBlock, Evidence, EvidenceStore


@lru_cache(maxsize=1)
def _schema() -> dict:
    return json.loads(config.SCHEMA_FILE.read_text(encoding="utf-8"))


def validate_schema(store: EvidenceStore) -> None:
    """Raises jsonschema.ValidationError if the store breaks contracts/evidence-store.schema.json."""
    jsonschema.validate(store.model_dump(mode="json", exclude_none=True), _schema())


def build(claim_id: str, evidences: list[Evidence], issues: list[str] | None = None) -> EvidenceStore:
    """issues = missing/unreadable items ("missing: repair estimate (C-03)"). Any issue -> status ambiguous.

    Duplicate evidence ids keep the first one and add an issue (never silently overwrite).
    Fraud and the finer consistency checks belong to Dev B and start empty here.
    """
    seen: set[str] = set()
    unique: list[Evidence] = []
    out_issues = list(issues or [])
    for ev in evidences:
        if ev.evidence_id in seen:
            out_issues.append(f"duplicate evidence dropped: {ev.evidence_id}")
            continue
        seen.add(ev.evidence_id)
        unique.append(ev)
    store = EvidenceStore(
        claim_id=claim_id,
        evidences=unique,
        consistency=ConsistencyBlock(status="ambiguous" if out_issues else "consistent", issues=out_issues),
    )
    validate_schema(store)
    return store
