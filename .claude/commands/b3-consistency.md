---
description: Dev B stage 3 — consistency auditor
---
Stage B3 (Dev B). Build `vericlaim/reasoning/consistency.py`.

Read only: `vericlaim/models.py`, `vericlaim/config.py`, `.claude/context/spec.md` (Required evidence, Fraud signals), `.claude/context/cases.md`.

Build `audit(store) -> (ConsistencyBlock, list[Check])`, deterministic, each Check = (code, passed, evidence_ids, text):
- required evidence present (description, >=1 image, estimate); list missing ones.
- incident date in policy period; estimate date >= incident date; declared vs estimate amount gap; zone agreement; severity agreement; declared damage vs image showing none.
- status: missing evidence -> ambiguous; any material contradiction -> inconsistent; else consistent.
Fraud scoring reuses these Checks (stage B4), so expose them.

Tests `tests/test_consistency.py`: status for each fixture equals the fixture's consistency.status; 003 reports the 3 contradictions with correct evidence ids; 002 reports missing estimate.
Done when tests pass. Update map.md. Reply in 5 lines max.
