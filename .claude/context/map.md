# Context map — read this instead of exploring the repo

Status: todo | wip | done. Update the row when a stage finishes (one-line edit).

| File | Owner | Status | Purpose | Depends on |
| --- | --- | --- | --- | --- |
| vericlaim/models.py | shared | done | Pydantic: Claim, Policy, Evidence, EvidenceStore, Decision, FraudSignal, ErrorState, label | — |
| vericlaim/config.py | shared | done | paths + thresholds + LLM env | — |
| tests/fixtures/evidence/CLM-SYN-00{1..4}.json | shared | done | golden EvidenceStores (Dev A target, Dev B input) | tools/build_fixtures.py |
| tests/test_contract.py | shared | done | schema + model tests | — |
| vericlaim/llm.py | B | done | LiteLLM wrapper: json mode, pydantic validate, 1 retry, token log, disabled if LLM_MODEL empty | config |
| vericlaim/ingestion/loader.py, validate.py | A | done | load claim + policy, validate, classify attachments | models |
| vericlaim/agents/form_agent.py | A | done | ev-form-*, ev-policy-* | models |
| vericlaim/agents/document_agent.py | A | done | PDF/txt -> ev-pdf-estimate-* | models, llm |
| vericlaim/agents/image_agent.py | A | todo | YOLO / VLM / svg-meta -> ev-image-<stem> | models |
| vericlaim/store.py | A | todo | assemble + jsonschema-validate EvidenceStore | models |
| vericlaim/orchestrator.py | A | todo | fixed steps, asyncio agents, error states, timings, calls decide() | all agents, arbiter |
| api/main.py | A | todo | FastAPI POST /claims/process, GET /claims/{id}, /health | orchestrator |
| app/streamlit_app.py | A | todo | demo UI + break-it toggle | orchestrator / results JSON |
| vericlaim/contract/clauses.py, retriever.py | B | done | split contract by clause, BM25 | — |
| vericlaim/contract/citations.py | B | done | validate ev-* and C-* citations | models, clauses |
| vericlaim/reasoning/consistency.py | B | done | deterministic contradiction checks | models, config |
| vericlaim/reasoning/fraud.py | B | done | weighted signals, noisy-OR score | models, config, consistency |
| vericlaim/reasoning/coverage_rules.py, arbiter.py | B | done | ordered rules -> Decision; decide(store, clauses) | all reasoning |
| vericlaim/reasoning/letter.py | B | done | French letter draft | Decision, clauses |
| eval/perturb.py, run_eval.py, metrics.py | B | todo | perturbation set, metrics -> results/eval-report.json | orchestrator |

## Read-only reference data (open one entry, not whole files, when possible)
- data/synthetic-dataset/claims.json, policies.json, expected-results.json — 4 cases (summary in cases.md)
- data/synthetic-dataset/contracts/auto-policy-synthetic.md — clauses C-01..C-05 (~1 KB)
- data/sample-claim/repair-estimate.txt — estimate layout for regex
- contracts/evidence-store.schema.json — official schema (mirrored by models.py)

## Never read
data/vehide/**, models/**, *.ipynb, *.docx, .env
