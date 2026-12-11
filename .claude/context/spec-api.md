# API contract (FastAPI <-> React). Source of truth = OpenAPI generated from the Pydantic models.

Base: `/api`. JSON everywhere except uploads (multipart) and files.
Types: run `python tools/export_openapi.py` -> `frontend/src/api/openapi.json`, then `npm run gen:api` (openapi-typescript) -> `frontend/src/api/schema.d.ts`. Never hand-write API types in the frontend.

## Claim lifecycle
`processed` means the pipeline returned an automatic decision. `in_review` means review is pending or the reviewer requested documents. `closed` means a reviewer recorded a definite coverage outcome.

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
| POST | /api/claims/{id}/documents | multipart: request_id, files[] | ClaimDetail de l’assuré, après retraitement |
| POST | /api/claims/{id}/documents/{request_id}/retry-notice | — | DocumentRequest |
| GET | /api/claims/{id}/audit | — | AuditEvent[] |
| GET | /api/files/{claim_id}/{name} | — | the file (images, pdf) |
| GET | /api/clauses | — | Clause[] {id, title, text} |
| GET | /api/metrics | — | {live: {counts_by_label, counts_by_route, automation_rate, review_rate, avg_processing_ms}, eval: results/eval-report.json or null} |

## Models (add to vericlaim/api_models.py, not models.py)
- ClaimSummary: claim_id, policy_id, incident_type, incident_date, declared_amount_eur, label, route, coverage_decision, fraud_risk, fraud_score, status, created_at, waiting_since
- ClaimDetail: summary, claim (Claim), store (EvidenceStore), decision (pipeline output), final_decision (`covered`, `not_covered`, or null), final_amount_eur (number or null), attachments [{name, kind: image|estimate|other, url}], audit (AuditEvent[])
- ReviewAction: action confirm|override|request_documents, final_decision covered|not_covered|null (required for override), eligible_amount_eur?, reason (min 10 chars, required for override and request_documents), reviewer (string, replaced by the signed-in name when authentication is enabled)
- AuditEvent: id, claim_id, at (UTC ISO), actor ("system" or reviewer), type (processed|reprocessed|confirmed|overridden|documents_requested), payload (dict)

## Login (`AUTH_REQUIRED=true`)
GET /api/auth/me, POST /api/auth/login {name, password}, POST /api/auth/logout -> {login_required, user}.
Protected routes require an HttpOnly session cookie and return 401 when it is missing. Create staff accounts with `python -m tools.add_user <name> agent|reviewer`. Agents can read and create claims. Reviewers can also review, reprocess, and seed claims. Clients register with `POST /api/auth/register` using their email and password. They can sign in immediately to create claims and see their own claims.

## Rules
- POST /api/claims refuses an incident date in the future (422). claim JSON may carry `photo_zones` {file name: zone}.
- A photo already attached to an earlier claim adds the signal `photo_reused` (exact same file only).
- A collision or glass claim with no damage seen on any photo goes to human review.
- Every pipeline run and every review writes an AuditEvent; audit rows are never updated or deleted.
- Document requests move the claim to `in_review` and record the requested documents in the audit reason.
- `ClaimDetail.document_request` exposes the active request and its reason. Delivery state and retry availability are staff-only. A reviewer can retry a failed, unavailable, or stale pending notice.
- Only the signed-in claimant can respond to the active request. The upload appends files and a new immutable decision run to the same claim. A stale request, closed claim, or duplicate filename returns 409. The claimant can read the request in the portal during an SMTP failure.
- Confirm accepts a definite pipeline outcome. Override requires an explicit `covered` or `not_covered` outcome. Both preserve the pipeline decision and save the reviewer outcome separately. A covered outcome may include an eligible amount.
- Closed claims reject review and reprocessing with 409. Confirming an undetermined pipeline result also returns 409.
- Errors: 422 with {detail} for bad input; pipeline failures still return a Decision with error_states.
- CORS: allow http://localhost:5173 only (config).
