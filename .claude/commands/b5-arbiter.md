---
description: Dev B stage 5 — blind arbiter (ordered rules + validated explanation)
---
Stage B5 (Dev B). Build `vericlaim/reasoning/coverage_rules.py` and `vericlaim/reasoning/arbiter.py`.

Read only: `vericlaim/models.py`, `vericlaim/config.py`, `.claude/context/spec.md` (Arbiter rule order), `.claude/context/cases.md`, signatures of consistency, fraud, citations, clauses, llm.

Build:
- `apply_rules(store, checks, fraud) -> Decision` — the 7 rules in order, first match wins, citations = clause ids + ev-* used, eligible amount for rule 7, confidence per spec.
- `decide(store, clauses) -> Decision` — runs audit, score, apply_rules; then explanation: LLM (if enabled) gets the rule result + store JSON, must cite ids; validate with citations.py; 1 regeneration; else a French template. The LLM never changes decision/route/amount.
- Input is the store and clause texts only: no paths, no file IO.

Tests `tests/test_arbiter.py`: parametrized over the 4 fixtures vs `data/synthetic-dataset/expected-results.json` (coverage_decision, route, required_citations subset, fraud_risk); 001 eligible 1550; a fake LLM returning an invented id triggers citation_invalid then template fallback; decide() works with attachment files removed.
Done when tests pass (this is gate G1 for Dev B). Update map.md. Reply in 5 lines max.
