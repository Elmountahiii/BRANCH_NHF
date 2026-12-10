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

# API + database
STORAGE_DIR = Path(os.getenv("STORAGE_DIR", str(ROOT / "storage")))  # database and uploaded files
DATABASE_URL = os.getenv("DATABASE_URL", "")                          # empty -> SQLite in STORAGE_DIR
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_UPLOAD_FILES = 10

# Orchestrator
AGENT_TIMEOUT_S = float(os.getenv("AGENT_TIMEOUT_S", "60"))  # per agent; timeout -> extraction_failed

# Image extraction
# best_new.pt (YOLOv8m-seg, trained on VehiDE) wins over the reference best.pt when present
_YOLO_NAME = "best_new.pt" if (MODELS_DIR / "best_new.pt").exists() else "best.pt"
IMAGE_YOLO_WEIGHTS = Path(os.getenv("IMAGE_YOLO_WEIGHTS", str(MODELS_DIR / _YOLO_NAME)))
IMAGE_SEVERITY_MINOR_MAX = 0.02     # total mask area ratio below -> minor
IMAGE_SEVERITY_MODERATE_MAX = 0.08  # below -> moderate, else severe
IMAGE_MIN_SIDE_PX = 64              # smaller raster -> low_quality
IMAGE_BLUR_MIN = 15.0               # Laplacian variance below -> low_quality (rasters only)
IMAGE_NO_DAMAGE_CONFIDENCE = 0.7    # YOLO found nothing: absence is weaker evidence
SVG_META_CONFIDENCE = 0.6           # <title>/<desc> reading, below LOW_CONFIDENCE_THRESHOLD -> human review
REVIEWED_DEMO_IMAGE_CONFIDENCE = 0.9  # manual findings for the verified synthetic illustration
VLM_MODEL = os.getenv("VLM_MODEL", "")  # e.g. ollama/llava:7b ; empty = no vision LLM
VLM_CONFIDENCE = 0.75

# LLM (local by default, via LiteLLM + Ollama). Empty LLM_MODEL disables LLM calls.
LLM_MODEL = os.getenv("LLM_MODEL", "")
LLM_API_BASE = os.getenv("LLM_API_BASE", "http://localhost:11434")
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "30"))
