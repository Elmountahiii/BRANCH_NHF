"""Shared settings. Thresholds live here so nobody hard-codes them."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SYNTHETIC_DIR = DATA_DIR / "synthetic-dataset"
CONTRACT_FILE = SYNTHETIC_DIR / "contracts" / "auto-policy-synthetic.md"
SCHEMA_FILE = ROOT / "contracts" / "evidence-store.schema.json"
FIXTURES_DIR = ROOT / "tests" / "fixtures" / "evidence"
RESULTS_DIR = ROOT / "results"
MODELS_DIR = ROOT / "models"

# Decision thresholds
FRAUD_REVIEW_THRESHOLD = 0.5    # score >= this -> fraud_review
FRAUD_MEDIUM_THRESHOLD = 0.3    # low < 0.3 <= medium < 0.5 <= high
LOW_CONFIDENCE_THRESHOLD = 0.7  # key evidence below this -> human_review
AMOUNT_MISMATCH_RATIO = 0.20    # declared vs estimate gap that counts as a mismatch
EARLY_IN_POLICY_DAYS = 30
LATE_DECLARATION_DAYS = 15

# Document extraction
OCR_MIN_PAGE_CHARS = 20          # PDF page with less text than this -> OCR
OCR_CONFIDENCE = 0.8             # confidence cap for fields read through OCR
OCR_LANG = os.getenv("OCR_LANG", "eng")
LLM_EXTRACTION_CONFIDENCE = 0.6  # LLM-recovered fields stay below LOW_CONFIDENCE_THRESHOLD -> human review

# LLM (local by default, via LiteLLM + Ollama). Empty LLM_MODEL disables LLM calls.
LLM_MODEL = os.getenv("LLM_MODEL", "")
LLM_API_BASE = os.getenv("LLM_API_BASE", "http://localhost:11434")
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "30"))
