"""
Run the full GraphShield pipeline in order.

    python scripts/run_pipeline.py                     # build everything
    python scripts/run_pipeline.py --with-experiments  # also re-run Model A vs B (Phase 4)
    python scripts/run_pipeline.py --with-seed-study   # also run the multi-seed robustness study

Needs: raw Elliptic CSVs in data/raw/, and a running Neo4j with GDS.
"""
import subprocess
import sys
import time

STEPS = [
    ("Prepare data",              "src.preprocessing.prepare_data"),
    ("Load graph into Neo4j",     "src.ingestion.load_graph"),
    ("Validate graph",            "src.ingestion.validate_graph"),
    ("GDS graph features",        "src.graph.gds_features"),
    ("Export graph features",     "src.graph.export_features"),
    ("Neighbour-risk features",   "ml.graph_features.neighbour_risk"),
    ("Train final model",         "ml.training.train_final"),
    ("Score + write risk to Neo4j", "ml.training.score_all"),
]
EXPERIMENTS = ("Model A vs B experiments", "ml.training.run_experiments")
SEED_STUDY = ("Seed study (robustness of graph gain)", "ml.training.seed_study")


def main() -> None:
    steps = list(STEPS)
    if "--with-experiments" in sys.argv:
        steps.insert(steps.index(("Train final model", "ml.training.train_final")), EXPERIMENTS)
    if "--with-seed-study" in sys.argv:
        steps.append(SEED_STUDY)

    start = time.perf_counter()
    for i, (name, module) in enumerate(steps, 1):
        print(f"\n{'=' * 60}\n[{i}/{len(steps)}] {name}  ({module})\n{'=' * 60}", flush=True)
        result = subprocess.run([sys.executable, "-m", module])
        if result.returncode != 0:
            sys.exit(f"\n❌ Pipeline stopped: '{name}' failed (exit code {result.returncode})")
    print(f"\n✅ Pipeline complete in {time.perf_counter() - start:.0f}s")


if __name__ == "__main__":
    main()