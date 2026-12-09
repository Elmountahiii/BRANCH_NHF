---
description: Dev B stage 7 — perturbation set + metrics
argument-hint: [build|run|report]
---
Stage B7 (Dev B). Part: $ARGUMENTS (default all). Build `eval/perturb.py`, `eval/run_eval.py`, `eval/metrics.py`.

Read only: `.claude/context/cases.md` (Perturbations), `vericlaim/models.py`, `orchestrator.process` signature.

Build:
- perturb: generate ~60 variants from the 4 cases into `eval/cases/<id>/` with `label.json` (coverage_decision, route, required_citations, fraud_label). Seeded; split.json with 1/3 dev, 2/3 test. Never tune on test.
- run: process every variant through the full pipeline, save decisions + per-step timings; catch everything.
- metrics -> `results/eval-report.json` + `results/eval-report.md`: decision and route accuracy, confusion matrices, human-review rate, invalid-citation rate, required-clause recall, fraud P/R/F1, mean/p95 latency per step, agent failure rate, LLM calls/tokens per claim, cost (0 EUR API, note hardware). Report dev and test separately.

Done when `python -m eval.run_eval --split test` writes the report. Do not invent numbers in replies: quote the report file. Update map.md. Reply in 5 lines max.
