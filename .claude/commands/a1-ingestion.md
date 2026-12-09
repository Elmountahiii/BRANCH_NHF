---
description: Dev A stage 1 — claim loader + validation
---
Stage A1 (Dev A). Build `vericlaim/ingestion/loader.py` and `vericlaim/ingestion/validate.py`.

Read only: `vericlaim/models.py`, `vericlaim/config.py`, `.claude/context/spec.md` (Error states), one entry of `data/synthetic-dataset/claims.json`, `data/sample-claim/claim.json`.

Build:
- `load_case(claim_id) -> (Claim, Policy, list[Path])` for synthetic cases; resolve attachment paths relative to the claims file.
- `load_folder(path)` for the sample-claim layout (claim.json + files), mapped to the same models.
- `validate(claim, policy, files) -> list[ValidationIssue]`: required fields, amount > 0, known policy, files exist, extension in {.json,.pdf,.txt,.png,.jpg,.jpeg,.svg}.
- `classify_attachment(path) -> "image" | "estimate" | "unknown"` by extension, then a cheap content check for .txt/.pdf.
- Raise nothing to the caller: return issues carrying ErrorState.invalid_input / low_quality.

Tests `tests/test_ingestion.py`: 4 cases load; malformed JSON, missing field, unknown policy, missing file, unsupported type each give the right issue.
Done when `pytest -q tests/test_ingestion.py` passes. Set A1 rows to done in `.claude/context/map.md`. Reply in 5 lines max.
