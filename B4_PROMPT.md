# Implement VeriClaim Dev B stage B4

I’m Dev B. Implement B4, the fraud risk scorer, and follow [AGENTS.md](AGENTS.md). B3 already audits the `EvidenceStore`. Reuse its structured `Check` results to build weighted, evidence-backed signals for the future arbiter.

Read the [B4 brief](.claude/commands/b4-fraud.md), the fraud signal table in the [shared spec](.claude/context/spec.md), the `Check` and `audit()` interfaces in [consistency.py](vericlaim/reasoning/consistency.py), `FraudSignal` and `FraudBlock` in [models.py](vericlaim/models.py), and the thresholds in [config.py](vericlaim/config.py).

## Implement

Create `vericlaim/reasoning/fraud.py` with `score(store, checks) -> (score, risk, list[FraudSignal])`.

- For the five comparison-based signals in the spec, use failed B3 checks with matching codes. Carry over the exact `evidence_ids` and write a neutral sentence describing what the sources disagree about. Count each signal weight once. Passing checks and checks outside the signal table contribute no weight.
- Handle the two timing signals using dates available in the store and the thresholds in config. `early_in_policy` uses the incident date and the policy start, with an incident on or after the start and fewer than `EARLY_IN_POLICY_DAYS` days later. `late_declaration` needs a traceable `declared_at` value and the incident date. The current fixtures lack `declared_at`, so that signal stays inactive for them. Report the upstream data gap and keep reads within `EvidenceStore`.
- Combine the weights with `1 - product(1 - weight)` and round to two decimals. Use `FRAUD_MEDIUM_THRESHOLD` and `FRAUD_REVIEW_THRESHOLD` to assign `low`, `medium`, or `high`. Return `unknown` when a B3 presence check fails (`missing_description`, `missing_image`, or `missing_estimate`), even if other checks identify contradictions.
- Update `store.fraud` with the same score and the signal texts for the official schema. Return the structured signals with their codes, weights, and evidence IDs. The result expresses risk and the observations behind it. Coverage and routing belong to B5.

## Verify

Add `tests/test_fraud.py` using the [golden EvidenceStores](tests/fixtures/evidence/) and the real B3 `audit()` output.

| Case | Expected B4 result |
| --- | --- |
| `CLM-SYN-001` | Score `0`, risk `low`, no signals. |
| `CLM-SYN-002` | Risk `unknown` because the estimate is missing. |
| `CLM-SYN-003` | Score `0.61`, risk `high`, with `amount_mismatch`, `estimate_before_incident`, and `severity_mismatch`. Each signal cites the actual records used in B3. |

Also check the early-policy threshold boundary and that an absent declaration date creates no late-declaration signal. Assert that `store.fraud` matches the returned score and texts, and that signal wording describes observations without accusing the claimant.

Limit changes to B4, its tests, and the B4 row in the [shared progress map](.claude/context/map.md). Treat the shared models and golden fixtures as read-only.

Run `python -m pytest -q tests/test_fraud.py`, then `python -m pytest -q`. Mark B4 done after the checks pass and report changed files, test results, and any data gap that affects the scoring.
