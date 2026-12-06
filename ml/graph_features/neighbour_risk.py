"""
Leakage-safe neighbour-risk features (two-stage / collective classification).

Stage 1: every transaction gets a risk score from a model that never saw labels
         from that transaction's own time step.
           - steps 1–34 : out-of-fold, GroupKFold over time steps
           - steps 35–49: model trained on all labelled steps 1–34
Stage 2: mean / max stage-1 score of each node's in- and out-neighbours.

Run: python -m ml.graph_features.neighbour_risk
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold
from xgboost import XGBClassifier

from ml.data import AGG, LOCAL, PROCESSED_DIR, SEED, TEST_STEPS, TRAIN_STEPS, load_base

STAGE1_FEATURES = LOCAL + AGG   # own features only: no graph, no time_step


def stage1_model(seed: int = SEED) -> XGBClassifier:
    return XGBClassifier(
        n_estimators=300, learning_rate=0.05, max_depth=6,
        subsample=0.8, colsample_bytree=0.8, tree_method="hist",
        eval_metric="aucpr", n_jobs=-1, random_state=seed,
    )


def stage1_scores(df: pd.DataFrame, seed: int = SEED, verbose: bool = True) -> pd.Series:
    scores = pd.Series(np.nan, index=df.index, name="stage1Score")
    labelled = df["y"].notna()

    # --- Training steps: out-of-fold by time step ---
    steps = np.array(TRAIN_STEPS)
    for fold, (fit_idx, hold_idx) in enumerate(GroupKFold(n_splits=5).split(steps, groups=steps), 1):
        fit_rows = df["time_step"].isin(steps[fit_idx]) & labelled
        hold_rows = df["time_step"].isin(steps[hold_idx])          # labelled AND unknown
        model = stage1_model(seed).fit(df.loc[fit_rows, STAGE1_FEATURES], df.loc[fit_rows, "y"].astype(int))
        scores[hold_rows] = model.predict_proba(df.loc[hold_rows, STAGE1_FEATURES])[:, 1]
        if verbose:
            print(f"  fold {fold}: held-out steps {sorted(steps[hold_idx].tolist())}")

    # --- Test steps: model trained on all labelled training steps ---
    fit_rows = df["time_step"].isin(TRAIN_STEPS) & labelled
    test_rows = df["time_step"].isin(TEST_STEPS)
    model = stage1_model(seed).fit(df.loc[fit_rows, STAGE1_FEATURES], df.loc[fit_rows, "y"].astype(int))
    scores[test_rows] = model.predict_proba(df.loc[test_rows, STAGE1_FEATURES])[:, 1]

    assert scores.notna().all(), "Some transactions have no stage-1 score"
    return scores


def neighbour_aggregates(df: pd.DataFrame, scores: pd.Series) -> pd.DataFrame:
    edges = pd.read_csv(PROCESSED_DIR / "edges.csv")
    score_by_tx = pd.Series(scores.values, index=df["txId"].values)
    edges["src_score"] = edges["src_txId"].map(score_by_tx)
    edges["dst_score"] = edges["dst_txId"].map(score_by_tx)

    incoming = edges.groupby("dst_txId")["src_score"].agg(nbrRiskMeanIn="mean", nbrRiskMaxIn="max")
    outgoing = edges.groupby("src_txId")["dst_score"].agg(nbrRiskMeanOut="mean", nbrRiskMaxOut="max")

    out = (df[["txId"]].set_index("txId")
           .join(incoming).join(outgoing)
           .fillna(0.0)                 # no in- or out-neighbours -> 0 risk
           .reset_index())
    out["stage1Score"] = scores.values  # kept for analysis only, NOT a model feature
    return out


def main() -> None:
    df = load_base()
    print("Stage 1: scoring all transactions")
    scores = stage1_scores(df)
    print("Stage 2: aggregating neighbour risk")
    risk = neighbour_aggregates(df, scores)
    risk.to_parquet(PROCESSED_DIR / "neighbour_risk.parquet", index=False)

    # Sanity check on TRAINING labels only
    check = risk.merge(df[["txId", "time_step", "y"]], on="txId")
    check = check[check["time_step"].isin(TRAIN_STEPS) & check["y"].notna()]
    print("\nMedian neighbour risk by class (training steps):")
    print(check.groupby("y")[["nbrRiskMeanIn", "nbrRiskMaxIn", "nbrRiskMeanOut", "nbrRiskMaxOut"]]
          .median().rename(index={0.0: "licit", 1.0: "illicit"}).T)
    print(f"\nSaved {len(risk):,} rows → neighbour_risk.parquet ✅")


if __name__ == "__main__":
    main()