---
description: Dev A stage 5 — store assembly + orchestrator
---
Stage A5 (Dev A). Build `vericlaim/store.py` and `vericlaim/orchestrator.py`.

Read only: `vericlaim/models.py`, `vericlaim/config.py`, signatures (def lines) of the agents and of `decide` in `vericlaim/reasoning/arbiter.py`. If arbiter does not exist yet, call a stub returning a fixed Decision.

Build:
- `store.build(claim_id, evidences, issues) -> EvidenceStore`: unique ids, jsonschema-validate against `config.SCHEMA_FILE`, missing attachments into consistency.issues.
- `orchestrator.process(claim_id | folder) -> Decision`: fixed steps (load -> validate -> agents in parallel with asyncio.gather + timeout -> store -> clauses -> decide). Each failure becomes an ErrorState; always returns a Decision. Record timings_ms per step and llm call counts in trace. Pass only the store and clause texts to decide().
- CLI: `python -m vericlaim.orchestrator CLM-SYN-001` writes `results/CLM-SYN-001.json`.

Tests `tests/test_orchestrator.py`: generated store for each case equals the fixture (ids + key attributes); field exact-match rate printed; a crashing agent still yields a Decision with an error state.
Done when tests pass. Update map.md. Reply in 5 lines max.
