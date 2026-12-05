"""
Train and save the production model: XGBoost on B_risk (chosen in Phase 4).

Run: python -m ml.training.train_final

Same protocol as the experiments, so the saved model reproduces the reported metrics:
  threshold from steps 30–34 (model fit on 1–29) -> final fit on 1–34 -> test on 35–49
"""
import json
from datetime import datetime, timezone

import xgboost
from sklearn.base import clone

from ml.data import FEATURE_SETS, PROJECT_ROOT, load_dataset
from ml.evaluation.metrics import best_f1_threshold, compute_metrics
from ml.training.run_experiments import MODELS, split

FEATURE_SET, MODEL = "B_risk", "xgboost"
MODEL_NAME = "xgb_b_risk"
MODEL_VERSION = "1.0.0"
HIGH_BAND = 0.90
MODELS_DIR = PROJECT_ROOT / "models"


def main() -> None:
    df = load_dataset()
    fit_df, val_df, train_df, test_df = split(df)
    cols = FEATURE_SETS[FEATURE_SET]

    val_model = clone(MODELS[MODEL]).fit(fit_df[cols], fit_df["y"])
    threshold = best_f1_threshold(val_df["y"], val_model.predict_proba(val_df[cols])[:, 1])

    final = clone(MODELS[MODEL]).fit(train_df[cols], train_df["y"])
    test_metrics = compute_metrics(test_df["y"], final.predict_proba(test_df[cols])[:, 1], threshold)

    MODELS_DIR.mkdir(exist_ok=True)
    model_file = f"{MODEL_NAME}.json"
    final.save_model(MODELS_DIR / model_file)

    metadata = {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "model_file": model_file,
        "feature_set": FEATURE_SET,
        "features": cols,
        "threshold": threshold,
        "high_band": HIGH_BAND,
        "train_steps": [1, 34],
        "test_steps": [35, 49],
        "test_metrics": test_metrics,
        "xgboost_version": xgboost.__version__,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (MODELS_DIR / f"{MODEL_NAME}.metadata.json").write_text(json.dumps(metadata, indent=2))

    print(f"Saved {model_file} + metadata")
    print(f"Threshold={threshold:.4f}  High band ≥ {HIGH_BAND}")
    print(f"Test PR-AUC={test_metrics['pr_auc']:.4f}  F1={test_metrics['f1']:.4f}  "
          f"P={test_metrics['precision']:.3f}  R={test_metrics['recall']:.3f}")


if __name__ == "__main__":
    main()