"""
Single source of truth for ML data: paths, time splits, feature sets, loading.
"""
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
SEED = 42

# ---------- Time-aware splits ----------
FIT_STEPS = list(range(1, 30))     # fit models for threshold selection
VAL_STEPS = list(range(30, 35))    # choose the decision threshold
TRAIN_STEPS = list(range(1, 35))   # final training (fit + val)
TEST_STEPS = list(range(35, 50))   # touched once, for final evaluation

# ---------- Feature groups ----------
LOCAL = [f"local_{i}" for i in range(1, 94)]
AGG = [f"agg_{i}" for i in range(1, 73)]
STRUCT = ["inDegree", "outDegree", "nbr2Hop"]          # Phase 3 survivors
NBR_RISK = ["nbrRiskMeanIn", "nbrRiskMaxIn", "nbrRiskMeanOut", "nbrRiskMaxOut"]

FEATURE_SETS = {
    "A_local":  LOCAL,
    "A_all":    LOCAL + AGG,
    "B_struct": LOCAL + AGG + STRUCT,
    "B_risk":   LOCAL + AGG + NBR_RISK,
    "B_full":   LOCAL + AGG + STRUCT + NBR_RISK,
}
FORBIDDEN = {"txId", "time_step", "label", "y"}


def load_base() -> pd.DataFrame:
    """All 203,769 transactions: labels, original features, structural graph features."""
    nodes = pd.read_csv(PROCESSED_DIR / "nodes.csv")
    feats = pd.read_parquet(PROCESSED_DIR / "features.parquet").drop(columns="time_step")
    graph = pd.read_parquet(PROCESSED_DIR / "graph_features.parquet", columns=["txId"] + STRUCT)

    df = (nodes.merge(feats, on="txId", validate="one_to_one")
               .merge(graph, on="txId", validate="one_to_one"))

    # Heavy-tailed counts -> log scale (helps Logistic Regression; trees don't care)
    df[STRUCT] = np.log1p(df[STRUCT].astype("float32"))

    # 1 = illicit, 0 = licit, NaN = unknown (never used for training or scoring)
    df["y"] = df["label"].map({"illicit": 1.0, "licit": 0.0})
    return df


def load_dataset() -> pd.DataFrame:
    """load_base() + leakage-safe neighbour-risk features."""
    risk_path = PROCESSED_DIR / "neighbour_risk.parquet"
    if not risk_path.exists():
        raise FileNotFoundError("Run first: python -m ml.graph_features.neighbour_risk")
    risk = pd.read_parquet(risk_path, columns=["txId"] + NBR_RISK)
    return load_base().merge(risk, on="txId", validate="one_to_one")