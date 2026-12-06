"""
GraphShield API.

Run from the project root:
    uvicorn backend.app.main:app --reload
Docs: http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import CORS_ORIGINS
from backend.app.db import read
from backend.app.model_service import ModelService
from backend.app.routers import stats, transactions
from src.utils.neo4j_conn import get_driver


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: one Neo4j driver and one model for the whole app
    app.state.driver = get_driver()
    app.state.driver.verify_connectivity()
    app.state.model = ModelService.load()
    yield
    # Shutdown
    app.state.driver.close()


app = FastAPI(
    title="GraphShield API",
    description="Explainable graph-based fraud investigation. "
                "riskScore/riskBand = PREDICTED; knownClass = CONFIRMED.",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS,
                   allow_methods=["GET"], allow_headers=["*"])

app.include_router(transactions.router)
app.include_router(stats.router)


@app.get("/health", tags=["health"])
def health(request: Request):
    request.app.state.driver.verify_connectivity()
    loaded = request.app.state.model.tag
    stored = [r["m"] for r in read(request,
        "MATCH (t:Transaction) WHERE t.riskModel IS NOT NULL RETURN DISTINCT t.riskModel AS m")]
    return {
        "status": "ok",
        "neo4j": "connected",
        "model": loaded,
        "scoresInNeo4j": stored,
        "scoresMatchModel": stored == [loaded],
    }