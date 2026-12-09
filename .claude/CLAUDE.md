# VeriClaim — HackShield E2 (auto insurance claim triage)

Pipeline: claim files -> validation -> form/document/image agents -> EvidenceStore -> clauses + consistency + fraud -> blind arbiter (ordered rules) -> Decision JSON + letter.
Two devs. Dev A = evidence side (input -> EvidenceStore) + React frontend (`frontend/`). Dev B = decision side (EvidenceStore -> Decision) + FastAPI/DB (`api/`). Boundary = `vericlaim/models.py` + `tests/fixtures/evidence/*.json`.

## Token rules (follow strictly)
- Read ONLY the files the current command lists. Start from `.claude/context/map.md` when unsure; never explore the repo with broad searches.
- Specs live in `.claude/context/spec.md`, case facts in `.claude/context/cases.md`. Do NOT read BRIEF.md, ARCHITECTURE.md, EVALUATION.md, RESULTS_EXPECTATIONS.md, EVALUATOR_GUIDE.md, DATASETS.md or the .docx unless the user asks.
- Never read `data/vehide/`, `models/`, notebooks, or whole JSON datasets when one entry is enough.
- Do not re-read a file you just wrote. Edit with small diffs; never rewrite a whole existing file.
- Run `pytest -q` (or one test file) instead of reasoning about whether code works. Paste only failing lines back into context.
- Final reply: max 5 lines — files changed, test result, next step. No code recap.

## Hard rules
- Never invent evidence, evidence IDs or contract clauses. Clauses exist only in `data/synthetic-dataset/contracts/auto-policy-synthetic.md` (C-01..C-05).
- Coverage, route and amount come from deterministic rules. The LLM only extracts fields from free text and writes explanations; every LLM output is validated with Pydantic, retried once, then falls back.
- The arbiter receives the EvidenceStore + clause texts only, never file paths or raw files.
- Every citation must exist (ev-* in the store, C-* in the contract). Fraud signals describe inconsistencies; never write "fraud detected".
- Missing/contradictory/low-confidence info -> human review. Agent failures become error states; the pipeline always reaches a decision.
- `models.py` and fixtures change only when the user says so (shared contract).
- No secrets in code; config via `.env` / `vericlaim/config.py` thresholds (never hard-code thresholds).

## Git
- Branches `feat/a-*` (Dev A) and `feat/b-*` (Dev B) -> PR into `team-XX`. Never push to `main`.
- Commit messages: no `Co-Authored-By` lines and no Claude session trailers. The developer is the only author.

## Commands
Stage prompts: `/a1-ingestion` .. `/a5-orchestrator` + `/f1-react-setup` .. `/f6-analytics` (Dev A), `/b1-clauses` .. `/b8-api-db` (Dev B).
Frontend reads only `.claude/context/ui.md` + `spec-api.md` + generated `schema.d.ts`; never reads Python files.
Shared: `/status`, `/fix-test`, `/integrate`, `/report-section`.
