"""Compare the model file, its SHAP explanation, and the score stored in Neo4j for one transaction."""
import json
import sys

import numpy as np
import xgboost as xgb

from ml.data import PROJECT_ROOT, load_dataset
from src.utils.neo4j_conn import DATABASE, get_driver

TX = int(sys.argv[1]) if len(sys.argv) > 1 else 72338353

meta = json.loads((PROJECT_ROOT / "models" / "xgb_b_risk.metadata.json").read_text())
model = xgb.XGBClassifier()
model.load_model(PROJECT_ROOT / "models" / meta["model_file"])
x = load_dataset().set_index("txId").loc[[TX], meta["features"]]

proba = float(model.predict_proba(x)[0, 1])
contrib = model.get_booster().predict(xgb.DMatrix(x), pred_contribs=True)[0]
shap_prob = float(1 / (1 + np.exp(-contrib.sum())))

with get_driver() as driver:
    rec = driver.execute_query(
        "MATCH (t:Transaction {txId: $id}) RETURN t.riskScore AS s, t.riskModel AS m",
        id=TX, database_=DATABASE)[0][0]

print(f"Transaction              : {TX}")
print(f"Model file predict_proba : {proba:.6f}")
print(f"Model file SHAP sum      : {shap_prob:.6f}")
print(f"Neo4j stored riskScore   : {rec['s']:.6f}   ({rec['m']})")
print(f"Model trained_at         : {meta['trained_at']}")