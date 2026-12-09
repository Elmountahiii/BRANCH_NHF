---
description: Dev B stage 2 — citation validator
---
Stage B2 (Dev B). Build `vericlaim/contract/citations.py`.

Read only: `vericlaim/models.py`, `vericlaim/contract/clauses.py` signatures.

Build `validate_citations(citations, store, clauses) -> list[str]` (empty = valid):
- every `ev-*` exists in store.ids(); every `C-*` exists in clauses; anything else is invalid.
- `extract_citations(text)` regex for ev-* and C-xx tokens in free text (LLM explanations).
- `check_support(decision, store)`: an eligible amount must cite ev-pdf-estimate-amount and ev-policy-deductible; not_covered must cite a C-* clause.

Tests `tests/test_citations.py`: valid set passes; fake `ev-made-up` and `C-09` are reported; explanation text with an invented id is caught.
Done when tests pass. Update map.md. Reply in 5 lines max.
