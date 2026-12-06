"""
Batch-score all 203,769 transactions and write riskScore / riskBand to Neo4j.

Run: python -m ml.training.score_all
"""
import json

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from xgboost import XGBClassifier

from ml.artifacts import model_tag
from ml.data import PROCESSED_DIR, PROJECT_ROOT, TEST_STEPS, load_dataset
from src.utils.neo4j_conn import DATABASE, get_driver

MODELS_DIR = PROJECT_ROOT / "models"
META_PATH = MODELS_DIR / "xgb_b_risk.metadata.json"
BATCH_SIZE = 10_000

INDEX_QUERIES = [
    "CREATE INDEX transaction_riskscore IF NOT EXISTS FOR (t:Transaction) ON (t.riskScore)",
    "CREATE INDEX transaction_riskband IF NOT EXISTS FOR (t:Transaction) ON (t.riskBand)",
]

WRITE_QUERY = """
UNWIND $rows AS row
MATCH (t:Transaction {txId: row.txId})
SET t.riskScore = row.riskScore,
    t.riskBand  = row.riskBand,
    t.riskModel = $modelVersion
"""


def to_band(scores: np.ndarray, threshold: float, high: float) -> np.ndarray:
    return np.select([scores >= high, scores >= threshold], ["high", "medium"], default="low")


def main() -> None:
    meta = json.loads(META_PATH.read_text())
    model = XGBClassifier()
    model.load_model(MODELS_DIR / meta["model_file"])

    df = load_dataset()
    scores = model.predict_proba(df[meta["features"]])[:, 1]
    out = pd.DataFrame({
        "txId": df["txId"],
        "riskScore": scores.astype(float),
        "riskBand": to_band(scores, meta["threshold"], meta["high_band"]),
    })
    out.to_parquet(PROCESSED_DIR / "risk_scores.parquet", index=False)

    # Sanity check: the saved model must reproduce the reported test PR-AUC
    check = out.merge(df[["txId", "time_step", "y", "label"]], on="txId")
    test = check[check["time_step"].isin(TEST_STEPS) & check["y"].notna()]
    pr_auc = average_precision_score(test["y"], test["riskScore"])
    assert abs(pr_auc - meta["test_metrics"]["pr_auc"]) < 1e-6, "Scores don't reproduce test PR-AUC"
    print(f"Reproduced test PR-AUC: {pr_auc:.4f} ✅")
    print("\nRisk band × confirmed class (all transactions):")
    print(pd.crosstab(check["riskBand"], check["label"], margins=True))

    rows = [{"txId": int(t), "riskScore": float(s), "riskBand": str(b)}
            for t, s, b in out.itertuples(index=False, name=None)]
    version = model_tag(meta, MODELS_DIR / meta["model_file"])   # name@version+fingerprint

    with get_driver() as driver:
        for q in INDEX_QUERIES:
            driver.execute_query(q, database_=DATABASE)
        for i in range(0, len(rows), BATCH_SIZE):
            driver.execute_query(WRITE_QUERY, rows=rows[i:i + BATCH_SIZE],
                                 modelVersion=version, database_=DATABASE)
            print(f"  written {min(i + BATCH_SIZE, len(rows)):,} / {len(rows):,}", end="\r")
    print(f"\nWrote riskScore / riskBand ({version}) to Neo4j ✅")


if __name__ == "__main__":
    main()