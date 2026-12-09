---
description: Dev A stage 6 — FastAPI + Streamlit demo
argument-hint: [api|ui]
---
Stage A6 (Dev A). Part: $ARGUMENTS (default both).

Read only: `vericlaim/models.py` (Decision), `orchestrator.process` signature, one file in `results/`.

api (`api/main.py`): POST /claims/process (claim JSON + uploaded files, saved to a temp dir), GET /claims/{id} (from results/), GET /health. Return `decision.to_output()`. Errors -> 422 with reason, never 500 for bad input. Test with FastAPI TestClient.

ui (`app/streamlit_app.py`): select CLM-SYN-001..004 or upload files -> run -> show: attachments, EvidenceStore table (id, source, claim, confidence), image detections, fraud signals with weights, decision label + citations (each clickable to its evidence/clause text), letter, timings. Sidebar "break it": drop estimate / corrupt PDF / stop LLM. Keep it one file, no custom CSS.

Done when API tests pass and `streamlit run app/streamlit_app.py` starts without error. Update map.md. Reply in 5 lines max.
