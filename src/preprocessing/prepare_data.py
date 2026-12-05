"""
Raw Elliptic CSVs -> clean files for Neo4j and ML.
Same logic as notebook 01 (Cells 5, 9 and 24), so the outputs are identical.

Run: python -m src.preprocessing.prepare_data
"""
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

LOCAL_COLS = [f"local_{i}" for i in range(1, 94)]
AGG_COLS = [f"agg_{i}" for i in range(1, 73)]
LABEL_MAP = {"1": "illicit", "2": "licit", "unknown": "unknown"}


def find_file(name: str) -> Path:
    matches = list(RAW_DIR.rglob(name))
    if not matches:
        raise FileNotFoundError(f"{name} not found under {RAW_DIR}. Download the dataset first (see README).")
    return matches[0]


def main() -> None:
    classes = pd.read_csv(find_file("elliptic_txs_classes.csv"))
    edges = pd.read_csv(find_file("elliptic_txs_edgelist.csv"))
    features = pd.read_csv(find_file("elliptic_txs_features.csv"), header=None)

    features.columns = ["txId", "time_step"] + LOCAL_COLS + AGG_COLS
    features[LOCAL_COLS + AGG_COLS] = features[LOCAL_COLS + AGG_COLS].astype("float32")

    classes["label"] = classes["class"].astype(str).map(LABEL_MAP)
    assert classes["label"].notna().all(), "Unmapped class values"

    nodes = features[["txId", "time_step"]].merge(
        classes[["txId", "label"]], on="txId", how="left", validate="one_to_one")
    assert nodes["label"].notna().all(), "Transactions without a class row"

    edges_out = (edges.drop_duplicates()
                      .query("txId1 != txId2")
                      .rename(columns={"txId1": "src_txId", "txId2": "dst_txId"}))
    endpoints = set(edges_out["src_txId"]) | set(edges_out["dst_txId"])
    assert endpoints <= set(nodes["txId"]), "Edges reference unknown transactions"

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    nodes.to_csv(PROCESSED_DIR / "nodes.csv", index=False)
    edges_out.to_csv(PROCESSED_DIR / "edges.csv", index=False)
    features.to_parquet(PROCESSED_DIR / "features.parquet", index=False)

    print(f"nodes.csv        {len(nodes):,} rows")
    print(f"edges.csv        {len(edges_out):,} rows")
    print(f"features.parquet {features.shape[0]:,} × {features.shape[1]}")


if __name__ == "__main__":
    main()