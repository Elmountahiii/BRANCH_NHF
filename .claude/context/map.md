# Context map — read this instead of exploring the repo

Status: todo | wip | done. Update the row when a stage finishes (one-line edit).

| File | Owner | Status | Purpose | Depends on |
| --- | --- | --- | --- | --- |
| vericlaim/models.py | shared | done | Pydantic: Claim, Policy, Evidence, EvidenceStore, Decision, FraudSignal, ErrorState, label | — |
| vericlaim/config.py | shared | done | paths + thresholds + LLM env | — |
| tests/fixtures/evidence/CLM-SYN-00{1..4}.json | shared | done | golden EvidenceStores (Dev A target, Dev B input) | tools/build_fixtures.py |
| tests/test_contract.py | shared | done | schema + model tests | — |
| vericlaim/llm.py | B | done | LiteLLM wrapper: json mode, pydantic validate, 1 retry, token log, disabled if LLM_MODEL empty | config |
| vericlaim/ingestion/loader.py, validate.py | A | done | load claim + policy, classify native PDF and scan candidates without running OCR at intake | models |
| vericlaim/agents/form_agent.py | A | done | ev-form-*, ev-policy-* | models |
| vericlaim/agents/document_agent.py | A | done | extract estimate fields from native and scanned uploads, distinguish OCR engine failure from unreadable pages | models, llm |
| vericlaim/agents/image_agent.py | A | done | YOLO / VLM / SVG evidence, verified demo SVG and raster smoke test with best_new.pt | models |
| vericlaim/store.py | A | done | assemble and validate EvidenceStore, retaining each estimate field's source and value when estimates differ | models |
| vericlaim/orchestrator.py | A | done | fixed steps, asyncio agents, error states, timings, calls decide(); four reference outcomes verified with both models off | all agents, arbiter |
| vericlaim/contract/clauses.py, retriever.py | B | done | split the contract and run BM25 in the live decision path, with retrieved and applied IDs recorded | — |
| vericlaim/contract/citations.py | B | done | validate ev-* and C-* citations | models, clauses |
| vericlaim/reasoning/consistency.py | B | done | deterministic contradiction checks | models, config |
| vericlaim/reasoning/fraud.py | B | done | weighted signals, noisy-OR score | models, config, consistency |
| vericlaim/reasoning/coverage_rules.py, arbiter.py | B | done | grounded ordered rules, human review for conflicting estimates, deterministic automatic explanations | all reasoning |
| vericlaim/reasoning/letter.py | B | done | French letter draft | Decision, clauses |
| eval/perturb.py, run_eval.py, metrics.py | B | done | frozen dev and test splits, rejected drafts and final citation validation -> results/eval-report.json | orchestrator |
| eval/run_independent.py, eval/independent/ | B | done | ten hand-labeled cases with versioned input and label hashes, field accuracy, and clause support -> results/independent-eval.json | orchestrator |

| vericlaim/db.py, api_models.py | B | done | SQLModel tables claim, decision_run, audit_event (append-only) | models |
| api/main.py, api/claims.py, tools/export_openapi.py | B | done | FastAPI, final reviewer outcome, closed-claim guard, OpenAPI export | orchestrator, db |
| Dockerfile, docker-compose.yml | shared | done | all four reference cases and a fresh upload with YOLO verified on an empty PostgreSQL stack | API, frontend |
| api/auth.py, api/notify.py, tools/add_user.py | shared | done | accounts and notifications, with persisted document-request delivery state and reviewer retry verified against a Mailpit outage | config, db, mailer |
| frontend/ (setup, api client, mocks, hooks) | A | done | Vite React TS, shadcn, TanStack Query, generated types | openapi.json or mocks |
| frontend/src/pages/QueuePage.tsx | A | done | claims queue + KPIs | F1 |
| frontend/src/pages/WorkspacePage.tsx | A | done | evidence, pipeline and reviewer outcomes, signals, letter, trace | F1 |
| frontend/src/components/review/ | A | done | review, claimant resubmission on the same claim, notice retry, and audit history | F3, B8 |
| frontend/src/pages/NewClaimPage.tsx | A | done | form + uploads | F1 |
| frontend/src/pages/AnalyticsPage.tsx, ClausesPage.tsx | A | done | metrics + clauses, live API | F1, B7, B8 |

UI spec: `.claude/context/ui.md`. API contract: `.claude/context/spec-api.md`.

## Read-only reference data (open one entry, not whole files, when possible)
- data/synthetic-dataset/claims.json, policies.json, expected-results.json — 4 cases (summary in cases.md)
- data/synthetic-dataset/contracts/auto-policy-synthetic.md — clauses C-01..C-05 (~1 KB)
- data/sample-claim/repair-estimate.txt — estimate layout for regex
- contracts/evidence-store.schema.json — official schema (mirrored by models.py)

## Never read
data/vehide/**, models/**, *.ipynb, *.docx, .env, frontend/node_modules/**, frontend/dist/**, storage/**
