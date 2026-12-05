"""
Phase 3 — compute structural graph features with Neo4j GDS
and write them onto Transaction nodes.

Run from the project root:
    python -m src.graph.gds_features

Safe to re-run: the projection is rebuilt and properties are overwritten.
No labels (knownClass) are loaded into GDS, so features are label-blind.
"""
import time

from src.utils.neo4j_conn import get_driver, DATABASE

GRAPH = "txGraph"
GDS_PROPERTIES = ["inDegree", "outDegree", "pageRank", "wccId", "louvainId"]


def run(driver, query: str, **params):
    records, _, _ = driver.execute_query(query, parameters_=params, database_=DATABASE)
    return records


# ---------------------------------------------------------------- 1. PROJECT
def project(driver) -> None:
    # Drop any leftover projection from a previous run (false = don't fail if missing)
    run(driver, "CALL gds.graph.drop($g, false) YIELD graphName RETURN graphName", g=GRAPH)

    rec = run(driver, """
        CALL gds.graph.project($g, 'Transaction', {
            FLOWS_TO:            {orientation: 'NATURAL'},
            FLOWS_TO_UNDIRECTED: {type: 'FLOWS_TO', orientation: 'UNDIRECTED'}
        })
        YIELD graphName, nodeCount, relationshipCount
        RETURN graphName, nodeCount, relationshipCount
    """, g=GRAPH)[0]
    print(f"Projected '{rec['graphName']}': {rec['nodeCount']:,} nodes, "
          f"{rec['relationshipCount']:,} relationships")


# ---------------------------------------------------------------- 2. RUN (mutate)
def degree(driver) -> None:
    for prop, orientation in [("outDegree", "NATURAL"), ("inDegree", "REVERSE")]:
        rec = run(driver, """
            CALL gds.degree.mutate($g, {
                relationshipTypes: ['FLOWS_TO'],
                orientation: $orientation,
                mutateProperty: $prop
            })
            YIELD centralityDistribution
            RETURN centralityDistribution.max AS maxDeg, centralityDistribution.mean AS meanDeg
        """, g=GRAPH, orientation=orientation, prop=prop)[0]
        print(f"  {prop:10s} max={rec['maxDeg']:.0f}  mean={rec['meanDeg']:.4f}")


def pagerank(driver) -> None:
    rec = run(driver, """
        CALL gds.pageRank.mutate($g, {
            relationshipTypes: ['FLOWS_TO'],
            mutateProperty: 'pageRank',
            dampingFactor: 0.85,
            maxIterations: 50
        })
        YIELD ranIterations, didConverge
        RETURN ranIterations, didConverge
    """, g=GRAPH)[0]
    print(f"  pageRank   iterations={rec['ranIterations']}  converged={rec['didConverge']}")


def wcc(driver) -> None:
    rec = run(driver, """
        CALL gds.wcc.mutate($g, {
            relationshipTypes: ['FLOWS_TO'],
            mutateProperty: 'wccId'
        })
        YIELD componentCount, componentDistribution
        RETURN componentCount, componentDistribution.max AS largest
    """, g=GRAPH)[0]
    print(f"  wcc        components={rec['componentCount']:,}  largest={rec['largest']:,}")


def louvain(driver) -> None:
    rec = run(driver, """
        CALL gds.louvain.mutate($g, {
            relationshipTypes: ['FLOWS_TO_UNDIRECTED'],
            mutateProperty: 'louvainId',
            concurrency: 1
        })
        YIELD communityCount, modularity, ranLevels
        RETURN communityCount, modularity, ranLevels
    """, g=GRAPH)[0]
    print(f"  louvain    communities={rec['communityCount']:,}  "
          f"modularity={rec['modularity']:.4f}  levels={rec['ranLevels']}")


# ---------------------------------------------------------------- 3. WRITE + 4. DROP
def write_and_drop(driver) -> None:
    rec = run(driver, """
        CALL gds.graph.nodeProperties.write($g, $props, ['Transaction'])
        YIELD propertiesWritten
        RETURN propertiesWritten
    """, g=GRAPH, props=GDS_PROPERTIES)[0]
    print(f"Wrote {rec['propertiesWritten']:,} property values to Neo4j")
    run(driver, "CALL gds.graph.drop($g) YIELD graphName RETURN graphName", g=GRAPH)
    print("Dropped in-memory projection")


# ---------------------------------------------------------------- Cypher-derived features
WCC_SIZE_QUERY = """
MATCH (t:Transaction)
WITH t.wccId AS groupId, collect(t) AS members
UNWIND members AS m
SET m.wccSize = size(members)
"""

LOUVAIN_SIZE_QUERY = """
MATCH (t:Transaction)
WITH t.louvainId AS groupId, collect(t) AS members
UNWIND members AS m
SET m.louvainSize = size(members)
"""

NEIGHBOUR_QUERY = """
MATCH (t:Transaction)
CALL (t) {
  SET t.nbr1Hop = COUNT { MATCH (t)--(n:Transaction) RETURN DISTINCT n },
      t.nbr2Hop = COUNT { MATCH (t)-[:FLOWS_TO]-{1,2}(n:Transaction)
                          WHERE n <> t RETURN DISTINCT n }
} IN TRANSACTIONS OF 10000 ROWS
"""


def cypher_features(driver) -> None:
    run(driver, WCC_SIZE_QUERY)
    print("  wccSize     written")
    run(driver, LOUVAIN_SIZE_QUERY)
    print("  louvainSize written")
    # CALL ... IN TRANSACTIONS needs an auto-commit transaction -> session.run
    with driver.session(database=DATABASE) as session:
        session.run(NEIGHBOUR_QUERY).consume()
    print("  nbr1Hop / nbr2Hop written")


def main() -> None:
    start = time.perf_counter()
    with get_driver() as driver:
        driver.verify_connectivity()
        project(driver)
        print("Running algorithms (mutate mode):")
        degree(driver)
        pagerank(driver)
        wcc(driver)
        louvain(driver)
        write_and_drop(driver)
        print("Cypher-derived features:")
        cypher_features(driver)
    print(f"\nDone in {time.perf_counter() - start:.1f}s ✅")


if __name__ == "__main__":
    main()