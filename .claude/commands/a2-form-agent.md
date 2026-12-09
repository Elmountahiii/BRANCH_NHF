---
description: Dev A stage 2 — form + policy evidence
---
Stage A2 (Dev A). Build `vericlaim/agents/form_agent.py`.

Read only: `vericlaim/models.py`, `.claude/context/spec.md` (Evidence IDs), `tests/fixtures/evidence/CLM-SYN-001.json` (target format), `vericlaim/ingestion/loader.py` signatures only.

Build `run(claim, policy, claim_ref, policy_ref) -> list[Evidence]`:
- ev-form-incident-date/type/declared-amount/description and ev-policy-coverage/period/deductible, confidence 1.0, source_ref as JSON pointer.
- Description hints with a keyword map (no LLM): zone (lateral, avant/front, arriere/rear, moteur/engine), severity (major->severe, low speed->minor). Only set keys that are found.

Tests `tests/test_form_agent.py`: for all 4 cases, ev-form-* and ev-policy-* evidence equal the fixture's (compare ids + attributes, ignore wording of `claim`).
Done when tests pass. Update map.md. Reply in 5 lines max.
