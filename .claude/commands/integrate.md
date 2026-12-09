---
description: Gate check — connect Dev A pipeline to Dev B decide() and verify the 4 cases
---
Read only `.claude/context/map.md` and `.claude/context/cases.md`.
1. Run `python -m vericlaim.orchestrator` for CLM-SYN-001..004.
2. For each, compare `results/<id>.json` with `data/synthetic-dataset/expected-results.json` (coverage_decision, route, required_citations, fraud_risk) and the generated store with the fixture.
3. Run `pytest -q`.
Reply with a 4-row table (case, expected, got, ok) + failing tests. If something fails, name the owner (A or B) from map.md and the smallest fix; do not fix without being asked.
