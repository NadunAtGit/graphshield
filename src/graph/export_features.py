"""
Export graph features from Neo4j to Parquet for ML.

Run: python -m src.graph.export_features

knownClass is deliberately NOT exported: labels stay in nodes.csv,
so features and labels are only ever joined on purpose.
"""
from pathlib import Path

import neo4j

from src.utils.neo4j_conn import get_driver, DATABASE

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = PROJECT_ROOT / "data" / "processed" / "graph_features.parquet"

EXPORT_QUERY = """
MATCH (t:Transaction)
RETURN t.txId        AS txId,
       t.inDegree    AS inDegree,
       t.outDegree   AS outDegree,
       t.pageRank    AS pageRank,
       t.wccId       AS wccId,
       t.wccSize     AS wccSize,
       t.louvainId   AS louvainId,
       t.louvainSize AS louvainSize,
       t.nbr1Hop     AS nbr1Hop,
       t.nbr2Hop     AS nbr2Hop
ORDER BY txId
"""


def main() -> None:
    with get_driver() as driver:
        df = driver.execute_query(
            EXPORT_QUERY,
            database_=DATABASE,
            result_transformer_=neo4j.Result.to_df,
        )

    # Integer-valued features come back as floats from GDS; store them as ints
    int_cols = ["inDegree", "outDegree", "wccId", "wccSize",
                "louvainId", "louvainSize", "nbr1Hop", "nbr2Hop"]
    df[int_cols] = df[int_cols].astype("int64")

    assert len(df) == 203_769, f"Expected 203,769 rows, got {len(df):,}"
    assert df.isna().sum().sum() == 0, "Missing graph feature values"

    df.to_parquet(OUT_PATH, index=False)
    print(f"Exported {df.shape[0]:,} rows × {df.shape[1]} cols → {OUT_PATH.name}")
    print(df.describe().T[["mean", "min", "max"]])


if __name__ == "__main__":
    main()