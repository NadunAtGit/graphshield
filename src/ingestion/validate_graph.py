"""
Check the Neo4j graph against the numbers measured in Phase 1 EDA.

Run: python -m src.ingestion.validate_graph
"""
from src.utils.neo4j_conn import get_driver, DATABASE

# (check name, Cypher returning one value, expected value from EDA)
CHECKS = [
    ("Transaction nodes",
     "MATCH (t:Transaction) RETURN count(t)", 203_769),
    ("FLOWS_TO relationships",
     "MATCH ()-[r:FLOWS_TO]->() RETURN count(r)", 234_355),
    ("Illicit nodes",
     "MATCH (t:Transaction {knownClass: 'illicit'}) RETURN count(t)", 4_545),
    ("Licit nodes",
     "MATCH (t:Transaction {knownClass: 'licit'}) RETURN count(t)", 42_019),
    ("Unknown nodes",
     "MATCH (t:Transaction {knownClass: 'unknown'}) RETURN count(t)", 157_205),
    ("Distinct time steps",
     "MATCH (t:Transaction) RETURN count(DISTINCT t.timeStep)", 49),
    ("Min time step",
     "MATCH (t:Transaction) RETURN min(t.timeStep)", 1),
    ("Max time step",
     "MATCH (t:Transaction) RETURN max(t.timeStep)", 49),
    ("Isolated nodes",
     "MATCH (t:Transaction) WHERE NOT (t)--() RETURN count(t)", 0),
    ("Self-loops",
     "MATCH (t:Transaction)-[:FLOWS_TO]->(t) RETURN count(*)", 0),
    ("Parallel relationships",
     """MATCH (s:Transaction)-[r:FLOWS_TO]->(d:Transaction)
        WITH s, d, count(r) AS c WHERE c > 1 RETURN count(*)""", 0),
    ("Max in-degree",
     "MATCH (t:Transaction) RETURN max(COUNT { (t)<-[:FLOWS_TO]-() })", 284),
    ("Max out-degree",
     "MATCH (t:Transaction) RETURN max(COUNT { (t)-[:FLOWS_TO]->() })", 472),
    ("Mean in-degree (rounded)",
     "MATCH (t:Transaction) RETURN round(avg(COUNT { (t)<-[:FLOWS_TO]-() }), 4)", 1.1501),
     ("Edges crossing time steps",
     """MATCH (s:Transaction)-[:FLOWS_TO]->(d:Transaction)
        WHERE s.timeStep <> d.timeStep RETURN count(*)""", 0),
]

# Measured here for the first time; compare with notebook Cells 14 and 16
# Measured here for the first time; compare with notebook Cell 20
# Measured in Neo4j; compare with notebook Cell 20 (pair_counts crosstab)
REPORT_ONLY = [
    ("Illicit -> illicit edges",
     """MATCH (:Transaction {knownClass: 'illicit'})-[:FLOWS_TO]->(:Transaction {knownClass: 'illicit'})
        RETURN count(*)"""),
]


def scalar(driver, query: str):
    records, _, _ = driver.execute_query(query, database_=DATABASE)
    return records[0][0]


def main() -> None:
    failures = 0
    with get_driver() as driver:
        print(f"{'Check':30s} {'Expected':>12s} {'Actual':>12s}  Result")
        print("-" * 66)
        for name, query, expected in CHECKS:
            actual = scalar(driver, query)
            ok = actual == expected
            failures += not ok
            print(f"{name:30s} {expected:>12,} {actual:>12,}  {'PASS' if ok else 'FAIL'}")

        print("\nReport only")
        for name, query in REPORT_ONLY:
            print(f"{name:30s} {scalar(driver, query):>12,}")

    print("\nAll checks passed ✅" if failures == 0 else f"\n{failures} check(s) FAILED ❌")

    if failures:
            raise SystemExit(f"\n{failures} check(s) FAILED ❌")
    print("\nAll checks passed ✅")

if __name__ == "__main__":
    main()
    