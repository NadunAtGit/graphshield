import math

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration

CAUGHT, MISSED = 67657844, 72338353   # case-study transactions


@pytest.fixture(scope="module")
def client():
    from backend.app.main import app
    try:
        c = TestClient(app)
        c.__enter__()                  # runs the lifespan: connect Neo4j, load model
    except Exception as exc:
        pytest.skip(f"Neo4j or model unavailable: {exc}")
    yield c
    c.__exit__(None, None, None)


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_overview_matches_dataset(client):
    body = client.get("/api/stats/overview").json()
    assert body["totalTransactions"] == 203_769
    assert body["byKnownClass"]["illicit"] == 4_545


def test_known_transaction(client):
    tx = client.get(f"/api/transactions/{CAUGHT}").json()
    assert tx["knownClass"] == "illicit" and tx["riskBand"] == "high"


def test_missing_transaction_is_404(client):
    assert client.get("/api/transactions/999").status_code == 404


def test_invalid_filter_is_422(client):
    assert client.get("/api/transactions?timeStep=60").status_code == 422


def test_explanation_adds_up_to_score(client):
    for tx_id in (CAUGHT, MISSED):
        exp = client.get(f"/api/transactions/{tx_id}/explanation").json()
        stored = client.get(f"/api/transactions/{tx_id}").json()["riskScore"]
        logit = exp["baseValue"] + sum(g["contribution"] for g in exp["groups"])
        assert 1 / (1 + math.exp(-logit)) == pytest.approx(stored, abs=1e-4)


def test_paging_is_stable_and_disjoint(client):
    url = "/api/transactions?knownClass=illicit&limit=25"
    page1 = [t["txId"] for t in client.get(url + "&offset=0").json()["items"]]
    again = [t["txId"] for t in client.get(url + "&offset=0").json()["items"]]
    page2 = [t["txId"] for t in client.get(url + "&offset=25").json()["items"]]
    assert page1 == again, "same page must return the same order"
    assert not set(page1) & set(page2), "pages must not overlap"


def test_neighbourhood_edges_reference_returned_nodes(client):
    g = client.get(f"/api/transactions/{CAUGHT}/neighbourhood?hops=2").json()
    ids = {n["txId"] for n in g["nodes"]}
    assert all(e["source"] in ids and e["target"] in ids for e in g["edges"])


def test_neo4j_scores_come_from_loaded_model(client):
    health = client.get("/health").json()
    assert health["scoresMatchModel"], (
        f"Neo4j scores {health['scoresInNeo4j']} were not produced by the loaded model "
        f"{health['model']}. Re-run: python -m ml.training.score_all")
