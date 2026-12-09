---
description: Dev B stage 4 — explainable fraud score
---
Stage B4 (Dev B). Build `vericlaim/reasoning/fraud.py`.

Read only: `vericlaim/models.py` (FraudSignal), `vericlaim/config.py`, `.claude/context/spec.md` (Fraud signals), `vericlaim/reasoning/consistency.py` signatures.

Build `score(store, checks) -> (float, risk, list[FraudSignal])`:
- signals and weights exactly as spec.md; noisy-OR score rounded to 2 decimals; each signal lists its evidence_ids and a neutral sentence ("Le montant declare differe du devis de 430 %"), never "fraude".
- risk bands from config; return "unknown" if required evidence is missing.
- also fill store.fraud (score + signal texts) for the official schema.

Tests `tests/test_fraud.py`: 001 score 0 low; 003 score 0.61 high with amount_mismatch, estimate_before_incident, severity_mismatch; 002 risk unknown; no signal text contains "fraud".
Done when tests pass. Update map.md. Reply in 5 lines max.
