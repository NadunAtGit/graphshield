"""
Seed study: is the graph gain larger than training randomness?

Phase 4 compared Model A and Model B with ONE random seed. Re-running on another
platform moved XGBoost's PR-AUC by up to ~0.004, about the size of the graph gain.
This study repeats the XGBoost comparison with several seeds. For each seed:
  1. rebuild the leakage-safe neighbour-risk features with that seed (in memory only)
  2. train A_all, B_struct, B_risk, B_full with the same protocol as run_experiments:
     threshold from steps 30-34, refit on 1-34, evaluate once on 35-49
The seed controls XGBoost's row/column subsampling in BOTH stages, so the spread
across seeds measures training randomness. Files used by the app are not modified.

Run:     python -m ml.training.seed_study        # 5 seeds
         python -m ml.training.seed_study 10     # 10 seeds
Outputs: reports/seed_study_runs.csv, reports/seed_study_summary.csv
"""
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.base import clone

from ml.data import FEATURE_SETS, NBR_RISK, REPORTS_DIR, load_base
from ml.evaluation.metrics import best_f1_threshold, compute_metrics
from ml.graph_features.neighbour_risk import neighbour_aggregates, stage1_scores
from ml.training.run_experiments import MODELS, split

COMPARED = ["A_all", "B_struct", "B_risk", "B_full"]
BASELINE = "A_all"
SEEDS = [42, 7, 123, 2024, 31337, 1, 99, 555, 8080, 4242]   # 42 = the original run


def run_seed(base: pd.DataFrame, seed: int) -> list[dict]:
    # Stage 1 + 2 with this seed: neighbour risk rebuilt from scratch
    scores = stage1_scores(base, seed=seed, verbose=False)
    risk = neighbour_aggregates(base, scores)[["txId"] + NBR_RISK]
    df = base.merge(risk, on="txId", validate="one_to_one")
    fit_df, val_df, train_df, test_df = split(df)

    rows = []
    for fs in COMPARED:
        cols = FEATURE_SETS[fs]
        proto = clone(MODELS["xgboost"]).set_params(random_state=seed)
        val_model = clone(proto).fit(fit_df[cols], fit_df["y"])
        threshold = best_f1_threshold(val_df["y"], val_model.predict_proba(val_df[cols])[:, 1])
        final = clone(proto).fit(train_df[cols], train_df["y"])
        m = compute_metrics(test_df["y"], final.predict_proba(test_df[cols])[:, 1], threshold)
        rows.append({"seed": seed, "feature_set": fs, **{k: m[k] for k in
                     ("pr_auc", "f1", "precision", "recall")}})
    return rows


def summarise(runs: pd.DataFrame) -> pd.DataFrame:
    wide = runs.pivot(index="seed", columns="feature_set", values="pr_auc")[COMPARED]
    n = len(wide)
    summary = pd.DataFrame({"pr_auc_mean": wide.mean(), "pr_auc_std": wide.std(ddof=1),
                            "pr_auc_min": wide.min(), "pr_auc_max": wide.max()})

    # Paired gains: each B vs A_all trained with the SAME seed
    gains = wide.drop(columns=BASELINE).sub(wide[BASELINE], axis=0)
    t_crit = stats.t.ppf(0.975, df=n - 1)
    half = t_crit * gains.std(ddof=1) / np.sqrt(n)
    summary["gain_mean"] = gains.mean()
    summary["gain_ci95_low"] = gains.mean() - half
    summary["gain_ci95_high"] = gains.mean() + half
    summary["seeds_with_gain"] = (gains > 0).sum()
    summary["n_seeds"] = n
    return summary.reindex(COMPARED)


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    if not 2 <= n <= len(SEEDS):
        sys.exit(f"Number of seeds must be between 2 and {len(SEEDS)}")
    seeds = SEEDS[:n]

    base = load_base()
    print(f"Seed study: XGBoost, {n} seeds, feature sets {COMPARED}\n", flush=True)

    all_rows, start = [], time.perf_counter()
    for i, seed in enumerate(seeds, 1):
        t0 = time.perf_counter()
        rows = run_seed(base, seed)
        all_rows += rows
        line = "  ".join(f"{r['feature_set']}={r['pr_auc']:.4f}" for r in rows)
        print(f"[{i}/{n}] seed={seed:<6} {line}  ({time.perf_counter() - t0:.0f}s)", flush=True)

    runs = pd.DataFrame(all_rows)
    summary = summarise(runs)
    REPORTS_DIR.mkdir(exist_ok=True)
    runs.to_csv(REPORTS_DIR / "seed_study_runs.csv", index=False)
    summary.to_csv(REPORTS_DIR / "seed_study_summary.csv")

    print("\n=== PR-AUC across seeds ===")
    print(summary[["pr_auc_mean", "pr_auc_std", "pr_auc_min", "pr_auc_max"]]
          .to_string(float_format="%.4f"))
    print(f"\n=== Paired gain vs {BASELINE} (same seed) ===")
    for fs in COMPARED[1:]:
        s = summary.loc[fs]
        verdict = ("reliable gain" if s["gain_ci95_low"] > 0
                   else "reliable loss" if s["gain_ci95_high"] < 0
                   else "no reliable difference")
        print(f"{fs:9s} mean {s['gain_mean']:+.4f}  95% CI [{s['gain_ci95_low']:+.4f}, "
              f"{s['gain_ci95_high']:+.4f}]  gain in {int(s['seeds_with_gain'])}/{n} seeds  -> {verdict}")
    print(f"\nSaved reports/seed_study_runs.csv and reports/seed_study_summary.csv "
          f"({time.perf_counter() - start:.0f}s)")


if __name__ == "__main__":
    main()
