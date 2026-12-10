# API contract (FastAPI <-> React). Source of truth = OpenAPI generated from the Pydantic models.

Base: `/api`. JSON everywhere except uploads (multipart) and files.
Types: run `python tools/export_openapi.py` -> `frontend/src/api/openapi.json`, then `npm run gen:api` (openapi-typescript) -> `frontend/src/api/schema.d.ts`. Never hand-write API types in the frontend.

## Claim lifecycle
status: `processed` (pipeline done, route automatic) | `in_review` (route human_review or fraud_review) | `closed` (reviewer acted, or automatic decision confirmed)

## Endpoints
| Method | Path | Body / query | Returns |
| --- | --- | --- | --- |
| GET | /health | — | {status, llm_enabled, version} |
| GET | /api/claims | ?status&route&risk&q&sort=waiting\|created\|score | ClaimSummary[] |
| POST | /api/claims | multipart: claim (JSON string), files[] | ClaimSummary (runs pipeline synchronously) |
| POST | /api/claims/seed | — | ClaimSummary[] (loads CLM-SYN-001..004, idempotent) |
| GET | /api/claims/{id} | — | ClaimDetail |
| POST | /api/claims/{id}/reprocess | ?drop=estimate\|image&llm=off | ClaimDetail ("break it" demo) |
| POST | /api/claims/{id}/review | ReviewAction | AuditEvent |
| GET | /api/claims/{id}/audit | — | AuditEvent[] |
| GET | /api/files/{claim_id}/{name} | — | the file (images, pdf) |
| GET | /api/clauses | — | Clause[] {id, title, text} |
| GET | /api/metrics | — | {live: {counts_by_label, counts_by_route, automation_rate, review_rate, avg_processing_ms}, eval: results/eval-report.json or null} |

## Models (add to vericlaim/api_models.py, not models.py)
- ClaimSummary: claim_id, policy_id, incident_type, incident_date, declared_amount_eur, label, route, coverage_decision, fraud_risk, fraud_score, status, created_at, waiting_since
- ClaimDetail: summary, claim (Claim), store (EvidenceStore), decision (Decision output), attachments [{name, kind: image|estimate|other, url}], audit (AuditEvent[])
- ReviewAction: action confirm|override|request_documents, final_decision covered|not_covered|null (required for override), eligible_amount_eur?, reason (min 10 chars, required for override and request_documents), reviewer (string; replaced by the signed-in name when login is on)
- AuditEvent: id, claim_id, at (UTC ISO), actor ("system" or reviewer), type (processed|reprocessed|confirmed|overridden|documents_requested), payload (dict)

## Login (on only when users.json exists; `python -m tools.add_user <name> agent|reviewer`)
GET /api/auth/me, POST /api/auth/login {name, password}, POST /api/auth/logout -> {login_required, user}.
HttpOnly session cookie. Without it: 401. agent = read + create; reviewer = also review, reprocess, seed (else 403).

## Rules
- POST /api/claims refuses an incident date in the future (422). claim JSON may carry `photo_zones` {file name: zone}.
- A photo already attached to an earlier claim adds the signal `photo_reused` (exact same file only).
- A collision or glass claim with no damage seen on any photo goes to human review.
- Every pipeline run and every review writes an AuditEvent; audit rows are never updated or deleted.
- Override keeps the original Decision; the final outcome is stored separately (final_decision, final_amount).
- Errors: 422 with {detail} for bad input; pipeline failures still return a Decision with error_states.
- CORS: allow http://localhost:5173 only (config).
