"""Assemble the EvidenceStore: unique ids, official JSON schema check, missing items as issues."""
from __future__ import annotations

import json
from collections import defaultdict
from functools import lru_cache

import jsonschema

from vericlaim import config
from vericlaim.models import ConsistencyBlock, Evidence, EvidenceStore

ESTIMATE_IDS = ("ev-pdf-estimate-amount", "ev-pdf-estimate-date", "ev-pdf-estimate-zone")


@lru_cache(maxsize=1)
def _schema() -> dict:
    return json.loads(config.SCHEMA_FILE.read_text(encoding="utf-8"))


def validate_schema(store: EvidenceStore) -> None:
    """Raises jsonschema.ValidationError if the store breaks contracts/evidence-store.schema.json."""
    jsonschema.validate(store.model_dump(mode="json", exclude_none=True), _schema())


def build(claim_id: str, evidences: list[Evidence], issues: list[str] | None = None) -> EvidenceStore:
    """Retain per-source estimate observations under their registered field IDs."""
    by_id = defaultdict(list)
    for evidence in evidences:
        by_id[evidence.evidence_id].append(evidence)

    unique: list[Evidence] = []
    out_issues = list(issues or [])
    for evidence_id, records in by_id.items():
        if len(records) > 1 and evidence_id in ESTIMATE_IDS and all(e.source_type == "pdf" for e in records):
            unique.append(_combine_estimates(records))
        else:
            unique.append(records[0])
            if len(records) > 1:
                out_issues.append(f"duplicate evidence dropped: {evidence_id}")
    store = EvidenceStore(
        claim_id=claim_id,
        evidences=unique,
        consistency=ConsistencyBlock(status="ambiguous" if out_issues else "consistent", issues=out_issues),
    )
    validate_schema(store)
    return store


def _combine_estimates(records: list[Evidence]) -> Evidence:
    records = sorted(records, key=lambda item: item.source_ref or "")
    first = records[0]
    conflict = any(e.attributes != first.attributes for e in records[1:])
    attributes = {} if conflict else dict(first.attributes)
    attributes["estimate_observations"] = [
        {"source_ref": e.source_ref, "confidence": e.confidence, "attributes": e.attributes} for e in records
    ]
    if conflict:
        attributes["estimate_conflict"] = True
    return first.model_copy(update={
        "source_ref": None if conflict else first.source_ref,
        "claim": " ".join(dict.fromkeys(e.claim for e in records)),
        "confidence": min(e.confidence for e in records),
        "attributes": attributes,
    })
