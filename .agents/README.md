# VeriClaim Codex guide for Dev B

Start a new Codex session in the repository and ask **“Implement Dev B stage B1 and run its tests.”** To resume existing work, ask **“Check Dev B status and identify the next ready stage.”** [Project instructions](../AGENTS.md)

## Your part of the pipeline

Your teammate owns Dev A and has implemented A1–A3 for intake, form evidence, and repair estimates. You own Dev B. Your code takes a validated `EvidenceStore` and policy clauses, checks for contradictions, and returns a `Decision` with coverage, review route, citations, fraud risk, and a letter draft. Dev A's orchestrator will call `decide(store, clauses)`.

You can build and test the decision logic with the [four golden EvidenceStores](../tests/fixtures/evidence/) while Dev A finishes the pipeline. Use the [shared progress map](../.claude/context/map.md) for stage status, the [shared spec](../.claude/context/spec.md) for rule order and evidence IDs, and the [case notes](../.claude/context/cases.md) for expected behavior.

## B1–B7 and their checks

| Stage | What to implement | Verification |
| --- | --- | --- |
| [B1 · Clauses and LLM wrapper](../.claude/commands/b1-clauses.md) | Parse C-01 through C-05, retrieve relevant clauses with BM25, and provide the optional LiteLLM JSON helper. Validate responses with Pydantic and retry once. An empty `LLM_MODEL` disables calls. | `pytest -q tests/test_contract_retrieval.py` checks clause count, retrieval, and disabled LLM behavior. |
| [B2 · Citations](../.claude/commands/b2-citations.md) | Validate evidence and clause IDs, extract citations from explanations, and check that an eligible amount cites both the estimate and deductible. | `pytest -q tests/test_citations.py` checks valid citations, invented references, and decision support. |
| [B3 · Consistency](../.claude/commands/b3-consistency.md) | Check for a description, an image, and an estimate. Compare dates, amounts, zones, and severity. Return a status and individual checks with evidence IDs for B4 to reuse. | `pytest -q tests/test_consistency.py` checks all four fixtures, including missing evidence in 002 and contradictions in 003. |
| [B4 · Fraud score](../.claude/commands/b4-fraud.md) | Match the spec's weights and risk bands. Combine signals with noisy-OR and cite the evidence behind each signal. Missing required evidence gives unknown risk. | `pytest -q tests/test_fraud.py` checks 001 at 0, 002 at unknown risk, and 003 at 0.61 with three signals. |
| [B5 · Arbiter](../.claude/commands/b5-arbiter.md) | Apply the seven rules in order and return the first match. Compute the eligible amount and confidence from the spec. Validate explanation citations and provide a French template fallback. The decision uses only the store and clauses. | `pytest -q tests/test_arbiter.py` checks the four expected outcomes, €1,550 for 001, citation fallback, and operation without attachments. |
| [B6 · Letter](../.claude/commands/b6-letter.md) | Draft a French letter for each outcome with the required amount or clause references. Use neutral language for review routes. Optional LLM edits must preserve numbers and clause IDs. | `pytest -q tests/test_letter.py` checks each route, amounts, citations, and review wording. |
| [B7 · Evaluation](../.claude/commands/b7-eval.md) | Generate seeded claim variants with separate development and test splits. Run the integrated pipeline and report accuracy, review rates, citations, fraud metrics, latency, failures, and LLM usage. | Run `python -m eval.run_eval --split test` after Dev A's orchestrator is available and check the generated reports. |

Update the shared map after verifying a stage. Use the [original stage briefs](../.claude/commands/) for signatures and edge cases. Start B5 with the golden fixtures, then check the live handoff with Dev A.

## Four reference outcomes

| Case | Expected outcome |
| --- | --- |
| `CLM-SYN-001` | Covered automatically, with €1,550 eligible after the deductible. |
| `CLM-SYN-002` | Human review, with unknown fraud risk. The missing estimate takes precedence over the image contradiction. |
| `CLM-SYN-003` | Fraud review, with high risk. The amount, estimate date, and severity conflict. |
| `CLM-SYN-004` | Automatically declined. The mechanical-failure exclusion takes precedence over the missing image. |

After integration, compare those outcomes and their citations with `data/synthetic-dataset/expected-results.json` and run the full test suite. Use measured values from `results/eval-report.json` in the French report and mark absent figures as `non mesuré`. [Integration checklist](../.claude/commands/integrate.md) · [Report brief](../.claude/commands/report-section.md)
