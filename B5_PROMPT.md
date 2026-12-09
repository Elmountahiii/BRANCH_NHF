# Implement VeriClaim Dev B stage B5

I’m Dev B. Implement B5, the decision arbiter, and follow [AGENTS.md](AGENTS.md). B1–B4 already provide policy clauses, citation validation, consistency checks, and fraud scoring. B5 combines those results into the `Decision` that Dev A’s orchestrator will consume.

Read the [B5 brief](.claude/commands/b5-arbiter.md), the arbiter rule order in the [shared spec](.claude/context/spec.md), and the [case notes](.claude/context/cases.md). Check the existing interfaces in [models.py](vericlaim/models.py), [config.py](vericlaim/config.py), [clauses.py](vericlaim/contract/clauses.py), [citations.py](vericlaim/contract/citations.py), [consistency.py](vericlaim/reasoning/consistency.py), [fraud.py](vericlaim/reasoning/fraud.py), and [llm.py](vericlaim/llm.py).

## Implement

1. **`vericlaim/reasoning/coverage_rules.py`** — implement `apply_rules(store, checks, fraud) -> Decision`. Apply the seven rules in order and stop at the first match.

   | Priority | Condition | Result |
   | --- | --- | --- |
   | 1 | Invalid input or unknown policy | `undetermined` · `human_review` |
   | 2 | Incident outside the policy period | `not_covered` · `automatic` · `C-01` |
   | 3 | Excluded or uncovered incident type | `not_covered` · `automatic` · `C-02` |
   | 4 | Required evidence missing or unreadable | `undetermined` · `human_review` · `C-03` · fraud risk `unknown` |
   | 5 | Fraud score at or above the configured threshold, or material inconsistency | `undetermined` · `fraud_review` · `C-01`, `C-04` |
   | 6 | Key evidence confidence below the configured threshold | `undetermined` · `human_review` |
   | 7 | Covered claim | `covered` · `automatic` · `C-01`, `C-05` · eligible amount `max(0, estimate − deductible)` |

   Include the evidence IDs used in each decision. A calculated amount requires both the estimate and deductible citations. Populate `missing_evidence` from the presence checks where applicable. Use the minimum confidence of the evidence used and apply the `0.8` multiplier per recorded error state, as specified. Rules 1–3 take precedence over fraud scoring and review. The current `EvidenceStore` has no upstream error-state field. Handle invalid or unknown policy inputs visible in the store and flag any intake error that A5 still needs to handle before this handoff.

2. **`vericlaim/reasoning/arbiter.py`** — implement `decide(store, clauses) -> Decision`. Run the existing audit and apply the ordered rules, using B4 scoring when the rules reach it. Keep the handoff limited to the store and supplied clauses so it works with raw attachments unavailable. In particular, pass `clauses=clauses` to B2’s `check_support()` to use the supplied policy mapping.
   - Finalize coverage, route, eligible amount, and citations with deterministic rules. Use a French explanation template when `LLM_MODEL` is empty or a valid explanation cannot be generated.
   - When enabled, use B1’s `complete_json()` to generate explanation text from the rule result and evidence. Validate citations in that text with `extract_citations()` and `validate_citations()`. If it cites an invented ID, record `citation_invalid`, allow one regeneration, and use the template if the regenerated text still fails validation. Keep the rule result intact and accumulate LLM calls, tokens, and elapsed time from both attempts in `Decision.trace`.

## Verify

Add `tests/test_arbiter.py`. Load the [golden EvidenceStores](tests/fixtures/evidence/) and compare each decision’s coverage, route, fraud risk, and required citation subset with [expected-results.json](data/synthetic-dataset/expected-results.json).

- **001** is automatically covered for **€1,550**. Verify the estimate and deductible evidence citations.
- **002** goes to human review with unknown risk. The missing estimate takes precedence over the image contradiction.
- **003** goes to fraud review with high risk.
- **004** is automatically declined under `C-02`. The exclusion takes precedence over missing evidence.
- Mock an LLM that keeps citing an invented ID. Check the retry, `citation_invalid`, template fallback, and unchanged coverage, route, and amount.
- Confirm `decide()` works with the in-memory store and clauses when access to raw files is unavailable.

Limit changes to the B5 implementation, its tests, and the B5 row in the [shared progress map](.claude/context/map.md). Treat shared models and golden fixtures as read-only. Run `python -m pytest -q tests/test_arbiter.py`, then `python -m pytest -q`. Mark B5 done after the checks pass and report any A5 handoff gap.
