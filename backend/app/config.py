from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = PROJECT_ROOT / "models"
METADATA_PATH = MODELS_DIR / "xgb_b_risk.metadata.json"

TRAIN_MAX_STEP = 34                       # scores at or before this step are in-sample
CORS_ORIGINS = ["http://localhost:5173"]  # React dev server (Phase 5B)