"""
Phase 4 — Model A vs Model B, tracked in MLflow.

Run: python -m ml.training.run_experiments

Protocol (time-aware, no test tuning):
  1. fit on steps 1–29, choose the F1-optimal threshold on steps 30–34
  2. refit on steps 1–34 with identical settings
  3. evaluate once on steps 35–49
"""
import time

import mlflow
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from ml.data import (FEATURE_SETS, FIT_STEPS, FORBIDDEN, PROCESSED_DIR, PROJECT_ROOT,
                     REPORTS_DIR, SEED, TEST_STEPS, TRAIN_STEPS, VAL_STEPS, load_dataset)
from ml.evaluation.metrics import best_f1_threshold, compute_metrics

EXPERIMENT = "graphshield-model-a-vs-b"

MODELS = {
    "logreg": Pipeline([
        ("scale", StandardScaler()),
        ("clf", LogisticRegression(max_iter=3000, class_weight="balanced")),
    ]),
    "random_forest": RandomForestClassifier(
        n_estimators=300, n_jobs=-1, random_state=SEED,
    ),
    "xgboost": XGBClassifier(
        n_estimators=400, learning_rate=0.05, max_depth=6,
        subsample=0.8, colsample_bytree=0.8, tree_method="hist",
        eval_metric="aucpr", n_jobs=-1, random_state=SEED,
    ),
}


def setup_mlflow() -> None:
    mlflow.set_tracking_uri(f"sqlite:///{(PROJECT_ROOT / 'mlflow.db').as_posix()}")
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        mlflow.create_experiment(EXPERIMENT,
                                 artifact_location=(PROJECT_ROOT / "mlartifacts").as_uri())
    mlflow.set_experiment(EXPERIMENT)


def split(df: pd.DataFrame):
    lab = df[df["y"].notna()].copy()
    lab["y"] = lab["y"].astype(int)
    pick = lambda steps: lab[lab["time_step"].isin(steps)]
    return pick(FIT_STEPS), pick(VAL_STEPS), pick(TRAIN_STEPS), pick(TEST_STEPS)


def main() -> None:
    for name, cols in FEATURE_SETS.items():
        assert not FORBIDDEN & set(cols), f"{name} contains a forbidden column"

    setup_mlflow()
    df = load_dataset()
    fit_df, val_df, train_df, test_df = split(df)
    print(f"fit={len(fit_df):,}  val={len(val_df):,}  train={len(train_df):,}  test={len(test_df):,}")
    print(f"Test illicit prevalence (PR-AUC baseline): {test_df['y'].mean():.4f}\n")

    results, predictions = [], []
    for fs_name, cols in FEATURE_SETS.items():
        for model_name, prototype in MODELS.items():
            t0 = time.perf_counter()
            with mlflow.start_run(run_name=f"{fs_name}__{model_name}"):
                # 1. threshold from validation window
                val_model = clone(prototype).fit(fit_df[cols], fit_df["y"])
                threshold = best_f1_threshold(val_df["y"], val_model.predict_proba(val_df[cols])[:, 1])

                # 2. refit on all training steps, 3. evaluate once on test
                final_model = clone(prototype).fit(train_df[cols], train_df["y"])
                scores = final_model.predict_proba(test_df[cols])[:, 1]
                metrics = compute_metrics(test_df["y"], scores, threshold)

                mlflow.log_params({
                    "feature_set": fs_name, "model": model_name, "n_features": len(cols),
                    "fit_steps": "1-29", "val_steps": "30-34",
                    "train_steps": "1-34", "test_steps": "35-49",
                })
                mlflow.log_metrics(metrics)

            results.append({"feature_set": fs_name, "model": model_name,
                            "n_features": len(cols), **metrics})
            predictions.append(
                test_df[["txId", "time_step", "y"]].assign(
                    score=scores, pred=(scores >= threshold).astype(int),
                    feature_set=fs_name, model=model_name)
            )
            print(f"{fs_name:9s} {model_name:14s} PR-AUC={metrics['pr_auc']:.4f}  "
                  f"F1={metrics['f1']:.4f}  P={metrics['precision']:.3f}  "
                  f"R={metrics['recall']:.3f}  ({time.perf_counter() - t0:.0f}s)")

    REPORTS_DIR.mkdir(exist_ok=True)
    res = pd.DataFrame(results).sort_values("pr_auc", ascending=False)
    res.to_csv(REPORTS_DIR / "model_results.csv", index=False)
    pd.concat(predictions).to_parquet(PROCESSED_DIR / "test_predictions.parquet", index=False)

    print("\n=== Results (sorted by PR-AUC) ===")
    print(res[["feature_set", "model", "pr_auc", "f1", "precision", "recall"]]
          .to_string(index=False, float_format="%.4f"))


if __name__ == "__main__":
    main()