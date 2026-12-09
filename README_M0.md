# VeriClaim — M0 (shared contract)

Copy these files into the root of the team branch of the starter repo (it already has `contracts/` and `data/`).

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python tools/build_fixtures.py    # regenerates tests/fixtures/evidence/*.json
pytest -q                         # 14 tests
```

- `vericlaim/models.py` — Pydantic models (EvidenceStore = official schema, Decision output, error states, 3-class label)
- `vericlaim/config.py` — paths and thresholds
- `tests/fixtures/evidence/` — golden EvidenceStores for CLM-SYN-001..004 (Dev A target, Dev B input)
- `tests/test_contract.py` — fixtures validated against `contracts/evidence-store.schema.json`
