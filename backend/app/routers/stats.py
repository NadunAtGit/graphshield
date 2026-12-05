from fastapi import APIRouter, Request

from backend.app.db import read
from backend.app.schemas import Overview

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/overview", response_model=Overview, summary="Dataset and model overview")
def overview(request: Request):
    rows = read(request, """
        MATCH (t:Transaction)
        RETURN t.knownClass AS knownClass, t.riskBand AS riskBand, count(*) AS n
    """)
    by_class, by_band = {}, {}
    for r in rows:
        by_class[r["knownClass"]] = by_class.get(r["knownClass"], 0) + r["n"]
        by_band[r["riskBand"]] = by_band.get(r["riskBand"], 0) + r["n"]

    meta = request.app.state.model.meta
    return {
        "totalTransactions": sum(by_class.values()),
        "byKnownClass": by_class,
        "byRiskBand": by_band,
        "crosstab": rows,
        "model": {k: meta[k] for k in ("model_name", "model_version", "feature_set", "threshold",
                                        "high_band", "train_steps", "test_steps", "test_metrics")},
    }