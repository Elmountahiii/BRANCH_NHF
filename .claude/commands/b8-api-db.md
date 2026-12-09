---
description: Dev B stage 8 — FastAPI + SQLModel database + audit trail
argument-hint: [db|api|openapi]
---
Stage B8 (Dev B). Part: $ARGUMENTS (default all). Build `vericlaim/db.py`, `vericlaim/api_models.py`, `api/main.py`, `tools/export_openapi.py`.

Read only: `.claude/context/spec-api.md`, `vericlaim/models.py`, `vericlaim/config.py`, signatures of `orchestrator.process` and `contract/clauses.load_clauses`. If the orchestrator is not ready, call a stub that loads `tests/fixtures/evidence/<id>.json` and `decide()`.

Build:
- db: SQLModel + SQLite (`DATABASE_URL` in config, Postgres-ready). Tables: claim (id, json, status, final_decision, final_amount, created_at), decision_run (claim_id, store_json, decision_json, created_at), audit_event (append-only). Uploaded files saved under `storage/<claim_id>/` (gitignored).
- api: every endpoint in spec-api.md; response_model on each route so OpenAPI is complete; CORS from config; review rules (override needs final_decision + reason; audit written in the same transaction).
- openapi: `tools/export_openapi.py` writes `frontend/src/api/openapi.json`.

Tests `tests/test_api.py` (TestClient, temp SQLite): seed -> 4 claims with expected labels; detail returns store + decision + attachments; override without reason -> 422; review creates AuditEvent and sets status closed; reprocess?drop=estimate -> route human_review; audit is append-only.
Done when tests pass and openapi.json is exported. Update map.md. Reply in 5 lines max.
