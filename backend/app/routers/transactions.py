from fastapi import APIRouter, HTTPException, Query, Request

from backend.app.config import TRAIN_MAX_STEP
from backend.app.db import read
from backend.app.schemas import (Explanation, InvestigationContext, KnownClass, Neighbourhood,
                                 RiskBand, Transaction, TransactionPage)

router = APIRouter(prefix="/api/transactions", tags=["transactions"])

TX_PROJECTION = "t {.txId, .timeStep, .knownClass, .riskScore, .riskBand, .inDegree, .outDegree}"

FILTER = """
MATCH (t:Transaction)
WHERE ($band IS NULL OR t.riskBand = $band)
  AND ($knownClass IS NULL OR t.knownClass = $knownClass)
  AND ($timeStep IS NULL OR t.timeStep = $timeStep)
"""


def with_period(tx: dict) -> dict:
    tx["scorePeriod"] = ("test (out-of-sample)" if tx["timeStep"] > TRAIN_MAX_STEP
                         else "training (in-sample)")
    return tx


@router.get("", response_model=TransactionPage, summary="Search / list transactions by risk")
def list_transactions(
    request: Request,
    band: RiskBand | None = None,
    knownClass: KnownClass | None = None,
    timeStep: int | None = Query(None, ge=1, le=49),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    params = {"band": band.value if band else None,
              "knownClass": knownClass.value if knownClass else None,
              "timeStep": timeStep}
    total = read(request, FILTER + "RETURN count(t) AS total", **params)[0]["total"]
    rows = read(request, FILTER + f"RETURN {TX_PROJECTION} AS tx "
                "ORDER BY t.riskScore DESC, t.txId SKIP $offset LIMIT $limit",
                **params, offset=offset, limit=limit)
    return {"total": total, "limit": limit, "offset": offset,
            "items": [with_period(r["tx"]) for r in rows]}


@router.get("/{tx_id}", response_model=Transaction, summary="One transaction")
def get_transaction(tx_id: int, request: Request):
    rows = read(request, f"MATCH (t:Transaction {{txId: $txId}}) RETURN {TX_PROJECTION} AS tx",
                txId=tx_id)
    if not rows:
        raise HTTPException(404, f"Transaction {tx_id} not found")
    return with_period(rows[0]["tx"])


def neighbourhood_query(hops: int) -> str:
    # hops is a validated int (1 or 2): safe to place in the pattern quantifier
    return f"""
MATCH (c:Transaction {{txId: $txId}})
MATCH p = (c)-[:FLOWS_TO]-{{1,{hops}}}(n:Transaction)
WHERE n <> c
WITH c, n, min(length(p)) AS distance
ORDER BY distance, n.riskScore DESC, n.txId
WITH c, collect(n {{.txId, .knownClass, .riskScore, .riskBand, distance: distance}}) AS rows
WITH c, size(rows) AS totalNeighbours, rows[..$limit] AS kept
WITH c, totalNeighbours, kept, [c.txId] + [r IN kept | r.txId] AS ids
UNWIND ids AS id
OPTIONAL MATCH (a:Transaction {{txId: id}})-[:FLOWS_TO]->(b:Transaction)
WHERE b.txId IN ids
WITH c, totalNeighbours, kept,
     collect(CASE WHEN b IS NULL THEN null ELSE {{source: a.txId, target: b.txId}} END) AS edges
RETURN c {{.txId, .knownClass, .riskScore, .riskBand, distance: 0}} AS centre,
       totalNeighbours, kept, edges
"""


@router.get("/{tx_id}/neighbourhood", response_model=Neighbourhood,
            summary="Nodes and edges around a transaction, for graph visualisation")
def get_neighbourhood(tx_id: int, request: Request,
                      hops: int = Query(1, ge=1, le=2),
                      limit: int = Query(100, ge=1, le=300)):
    rows = read(request, neighbourhood_query(hops), txId=tx_id, limit=limit)
    if not rows:
        raise HTTPException(404, f"Transaction {tx_id} not found")
    r = rows[0]
    return {"centre": tx_id, "hops": hops, "totalNeighbours": r["totalNeighbours"],
            "truncated": r["totalNeighbours"] > limit,
            "nodes": [r["centre"]] + r["kept"], "edges": r["edges"]}


@router.get("/{tx_id}/explanation", response_model=Explanation,
            summary="Why did the model give this score? (SHAP contributions)")
def get_explanation(tx_id: int, request: Request):
    try:
        exp = request.app.state.model.explain(tx_id)
    except KeyError:
        raise HTTPException(404, f"Transaction {tx_id} not found")
    meta = request.app.state.model.meta
    s = exp["riskScore"]
    exp["riskBand"] = "high" if s >= meta["high_band"] else "medium" if s >= meta["threshold"] else "low"
    return exp


CONTEXT_QUERY = """
MATCH (c:Transaction {txId: $txId})
CALL (c) {
  MATCH (c)-[:FLOWS_TO]-{1,2}(n:Transaction)
  WHERE n <> c
  WITH DISTINCT n
  RETURN count(n) AS nbrs,
         count(CASE WHEN n.riskBand = 'high' THEN 1 END) AS highRisk,
         count(CASE WHEN n.knownClass = 'illicit' THEN 1 END) AS confirmedIllicit
}
OPTIONAL CALL (c) {
  MATCH p = SHORTEST 1 (c)-[:FLOWS_TO]-{1,6}(k:Transaction WHERE k.knownClass = 'illicit' AND k <> c)
  RETURN p ORDER BY length(p) LIMIT 1
}
RETURN nbrs, highRisk, confirmedIllicit,
       COUNT { MATCH (c)<-[:FLOWS_TO]-{1,2}(u:Transaction) WHERE u.riskBand = 'high'
               RETURN DISTINCT u } AS upstreamHighRisk,
       COUNT { MATCH (c)-[:FLOWS_TO]->{1,2}(d:Transaction) WHERE d.riskBand = 'high'
               RETURN DISTINCT d } AS downstreamHighRisk,
       CASE WHEN p IS NULL THEN null ELSE length(p) END AS hops,
       CASE WHEN p IS NULL THEN [] ELSE [x IN nodes(p) | x.txId] END AS path
"""


@router.get("/{tx_id}/context", response_model=InvestigationContext,
            summary="Graph context: nearby predicted risk and confirmed illicit activity")
def get_context(tx_id: int, request: Request):
    rows = read(request, CONTEXT_QUERY, txId=tx_id)
    if not rows:
        raise HTTPException(404, f"Transaction {tx_id} not found")
    r = rows[0]
    return {"txId": tx_id, "neighboursWithin2Hops": r["nbrs"], "highRiskWithin2Hops": r["highRisk"],
            "upstreamHighRisk": r["upstreamHighRisk"], "downstreamHighRisk": r["downstreamHighRisk"],
            "confirmedIllicitWithin2Hops": r["confirmedIllicit"],
            "hopsToNearestConfirmedIllicit": r["hops"], "pathToNearestConfirmedIllicit": r["path"]}