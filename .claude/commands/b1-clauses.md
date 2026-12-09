---
description: Dev B stage 1 — contract clauses + BM25 retrieval + llm.py
---
Stage B1 (Dev B). Build `vericlaim/contract/clauses.py`, `vericlaim/contract/retriever.py`, `vericlaim/llm.py`.

Read only: `data/synthetic-dataset/contracts/auto-policy-synthetic.md`, `vericlaim/config.py`, `.claude/context/spec.md` (LLM).

Build:
- `load_clauses() -> dict[str, Clause(id, title, text)]` by splitting on `## Clause C-xx`.
- `retrieve(query, k=3) -> list[Clause]` with rank_bm25 (lowercase, simple tokenizer, French + English words).
- `llm.py`: `complete_json(prompt, schema: type[BaseModel]) -> (obj | None, usage)` via LiteLLM; returns None without calling when LLM_MODEL empty; one retry on invalid JSON; usage = calls, tokens, ms.

Tests `tests/test_contract_retrieval.py`: exactly 5 clauses; queries "mechanical failure engine" -> C-02 in top 1, "missing evidence" -> C-03, "contradiction date amount" -> C-04, "deductible" -> C-05; llm disabled returns None.
Done when tests pass. Update map.md. Reply in 5 lines max.
