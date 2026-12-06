"""
Loads the saved model + feature table once, and explains single predictions.

Explanations use XGBoost's built-in SHAP values (pred_contribs=True):
each feature's contribution in log-odds; bias + sum(contributions) = model logit.
"""
import json

import numpy as np
import xgboost as xgb

from backend.app.config import METADATA_PATH, MODELS_DIR
from ml.artifacts import model_tag
from ml.data import load_dataset

GROUP_LABELS = {
    "local": "Own transaction features",
    "agg": "Neighbourhood aggregates (dataset)",
    "nbrRisk": "Neighbour risk (graph)",
}


def feature_group(name: str) -> str:
    if name.startswith("local_"):
        return GROUP_LABELS["local"]
    if name.startswith("agg_"):
        return GROUP_LABELS["agg"]
    return GROUP_LABELS["nbrRisk"]


class ModelService:
    def __init__(self, booster: xgb.Booster, metadata: dict, features, tag: str):
        self.booster = booster
        self.meta = metadata
        self.features = features
        self.cols = metadata["features"]
        self.tag = tag   # name@version+fingerprint of the exact model file loaded

    @classmethod
    def load(cls) -> "ModelService":
        meta = json.loads(METADATA_PATH.read_text())
        model_path = MODELS_DIR / meta["model_file"]
        model = xgb.XGBClassifier()
        model.load_model(model_path)
        features = load_dataset().set_index("txId")[meta["features"]]
        return cls(model.get_booster(), meta, features, model_tag(meta, model_path))

    def explain(self, tx_id: int, top_n: int = 8) -> dict:
        if tx_id not in self.features.index:
            raise KeyError(tx_id)
        x = self.features.loc[[tx_id]]
        contrib = self.booster.predict(xgb.DMatrix(x), pred_contribs=True)[0]
        bias, values = float(contrib[-1]), contrib[:-1]
        risk = float(1 / (1 + np.exp(-(bias + values.sum()))))

        groups: dict[str, float] = {}
        for name, v in zip(self.cols, values):
            groups[feature_group(name)] = groups.get(feature_group(name), 0.0) + float(v)

        top_idx = np.argsort(-np.abs(values))[:top_n]
        return {
            "txId": tx_id,
            "riskScore": risk,
            "baseValue": bias,
            "groups": [{"group": g, "contribution": c}
                       for g, c in sorted(groups.items(), key=lambda kv: -abs(kv[1]))],
            "topFeatures": [{"feature": self.cols[i], "group": feature_group(self.cols[i]),
                             "value": float(x.iloc[0, i]), "contribution": float(values[i])}
                            for i in top_idx],
            "note": ("Contributions are SHAP values in log-odds. Positive pushes towards illicit, "
                     "negative towards licit. Features are anonymised in the Elliptic dataset, so "
                     "group totals are the most interpretable view."),
        }