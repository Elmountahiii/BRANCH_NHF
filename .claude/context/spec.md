# Compact spec (source of truth for all stages)

## Evidence IDs (fixed; rules rely on these names)
| ID | source_type | attributes |
| --- | --- | --- |
| ev-form-incident-date | form | incident_date |
| ev-form-incident-type | form | incident_type |
| ev-form-declared-amount | form | amount_eur |
| ev-form-description | form | text, zone?, severity? |
| ev-policy-coverage | contract | coverage[], product |
| ev-policy-period | contract | effective_from, effective_to |
| ev-policy-deductible | contract | deductible_eur |
| ev-pdf-estimate-amount | pdf | amount_eur |
| ev-pdf-estimate-date | pdf | estimate_date |
| ev-pdf-estimate-zone | pdf | zone |
| ev-image-<file-stem> | image | damage_detected, damage_types[], zone?, severity (none/minor/moderate/severe), backend (yolo/vlm/svg-meta/manual) |

source_ref = JSON pointer or `file#field`. Missing attachments are NOT evidence: they go to consistency.issues and Decision.missing_evidence.

## Required evidence (rule 4)
Description + at least one damage image + a repair estimate. Unreadable (low_quality) counts as missing.

## Arbiter rule order (first match wins)
1. invalid_input or unknown policy -> undetermined, human_review
2. collision outside policy period -> not_covered, automatic, [C-01]
3. declared mechanical_failure -> not_covered, automatic, [C-02]. Other incident types and collision without collision_damage coverage go to human review when the synthetic policy has no applicable clause.
4. required evidence missing/unreadable -> undetermined, human_review, fraud_risk=unknown, [C-03]
5. fraud_score >= FRAUD_REVIEW_THRESHOLD or consistency=inconsistent -> undetermined, fraud_review, [C-01, C-04]
6. key evidence confidence < LOW_CONFIDENCE_THRESHOLD -> undetermined, human_review
7. else covered, automatic, eligible = estimate - deductible (min 0), [C-01, C-05]
Rules 1-3 skip fraud review (a declined claim pays nothing). Citations also list the ev-* used.
Confidence = min confidence of evidence used, x0.8 per error state.

Competing estimates with different extracted values go to human review before missing-evidence and fraud scoring rules. Keep each source and value in the registered estimate field's `estimate_observations`.

The arbiter verifies applicable provisions with BM25 against the supplied synthetic policy. Failed lookup or a changed provision sends the claim to review. The policy coverage evidence records retrieved and applied clause IDs under `clause_retrieval`.

## Fraud signals (noisy-OR: score = 1 - prod(1 - w))
| code | w | fires when |
| --- | --- | --- |
| amount_mismatch | 0.35 | abs(declared - estimate) / estimate > AMOUNT_MISMATCH_RATIO |
| estimate_before_incident | 0.30 | estimate_date < incident_date |
| damage_not_visible | 0.20 | damage declared on a zone, image of that zone shows none |
| severity_mismatch | 0.15 | description severity != image severity (ordinal gap >= 1, ignore if unknown) |
| zone_mismatch | 0.15 | declared zone vs estimate/image zone differ |
| early_in_policy | 0.10 | incident < EARLY_IN_POLICY_DAYS after effective_from |
| late_declaration | 0.10 | declared_at - incident_date > LATE_DECLARATION_DAYS |
fraud_risk: low < 0.3 <= medium < 0.5 <= high; unknown when rule 4 fired.

## Error states
invalid_input, low_quality, extraction_failed, citation_invalid, needs_human_review.

## Decision JSON
See `Decision` in models.py; write with `decision.to_output()` to `results/<claim_id>.json`.
Label: covered->COVERED, not_covered->NOT_COVERED, any review route->HUMAN_REVIEW.

## LLM
LiteLLM -> Ollama (`LLM_MODEL`, e.g. ollama/qwen2.5:7b-instruct). Empty LLM_MODEL = no calls, deterministic fallback everywhere. Automatic decisions always use deterministic coverage and payout wording. Log calls, tokens, latency in Decision.trace.
