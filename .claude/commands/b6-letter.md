---
description: Dev B stage 6 — decision letter draft
---
Stage B6 (Dev B). Build `vericlaim/reasoning/letter.py`.

Read only: `vericlaim/models.py` (Decision).

Build `draft(decision, clauses) -> str`: French template per route (accept with amount and deductible, decline quoting the clause title, human/fraud review = "dossier transmis pour examen", no accusation). Header "PROJET - NON CONTRACTUEL". Optional LLM polish only if enabled, and its output must keep every number and clause id from the template (check, else keep template).

Tests `tests/test_letter.py`: one per route; amounts and clause ids present; review letters contain no "fraude".
Done when tests pass. Update map.md. Reply in 5 lines max.
