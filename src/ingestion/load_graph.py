"""
Load the Elliptic transaction graph into Neo4j.

Run from the project root:
    python -m src.ingestion.load_graph

Safe to re-run: MERGE + a uniqueness constraint mean no duplicates.
"""
import time
from pathlib import Path

import pandas as pd

from src.utils.neo4j_conn import get_driver, DATABASE

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
BATCH_SIZE = 10_000

# ---------- Schema: constraints and indexes BEFORE loading ----------
SCHEMA_QUERIES = [
    """CREATE CONSTRAINT transaction_txid IF NOT EXISTS
       FOR (t:Transaction) REQUIRE t.txId IS UNIQUE""",
    """CREATE INDEX transaction_timestep IF NOT EXISTS
       FOR (t:Transaction) ON (t.timeStep)""",
    """CREATE INDEX transaction_knownclass IF NOT EXISTS
       FOR (t:Transaction) ON (t.knownClass)""",
]

# ---------- Batched import queries ----------
NODE_QUERY = """
UNWIND $rows AS row
MERGE (t:Transaction {txId: row.txId})
SET t.timeStep   = row.timeStep,
    t.knownClass = row.knownClass
"""

EDGE_QUERY = """
UNWIND $rows AS row
MATCH (s:Transaction {txId: row.src})
MATCH (d:Transaction {txId: row.dst})
MERGE (s)-[:FLOWS_TO]->(d)
"""


def create_schema(driver) -> None:
    for q in SCHEMA_QUERIES:
        driver.execute_query(q, database_=DATABASE)
    driver.execute_query("CALL db.awaitIndexes(300)", database_=DATABASE)
    print("Schema ready (constraint + indexes online)")


def load_in_batches(driver, query: str, rows: list[dict], name: str) -> None:
    total = len(rows)
    start = time.perf_counter()
    for i in range(0, total, BATCH_SIZE):
        batch = rows[i : i + BATCH_SIZE]
        driver.execute_query(query, rows=batch, database_=DATABASE)
        print(f"  {name}: {min(i + BATCH_SIZE, total):,} / {total:,}", end="\r")
    print(f"\n  {name} loaded in {time.perf_counter() - start:.1f}s")


def main() -> None:
    nodes = pd.read_csv(PROCESSED_DIR / "nodes.csv")
    edges = pd.read_csv(PROCESSED_DIR / "edges.csv")

    # Convert to plain Python types (the driver can't send numpy types reliably)
    node_rows = [
        {"txId": int(tx), "timeStep": int(step), "knownClass": str(cls)}
        for tx, step, cls in nodes[["txId", "time_step", "label"]].itertuples(index=False, name=None)
    ]
    edge_rows = [
        {"src": int(s), "dst": int(d)}
        for s, d in edges[["src_txId", "dst_txId"]].itertuples(index=False, name=None)
    ]

    with get_driver() as driver:
        driver.verify_connectivity()
        print("Connected to Neo4j")
        create_schema(driver)
        load_in_batches(driver, NODE_QUERY, node_rows, "Nodes")
        load_in_batches(driver, EDGE_QUERY, edge_rows, "Relationships")

    print("Import complete ✅  Next: python -m src.ingestion.validate_graph")


if __name__ == "__main__":
    main()