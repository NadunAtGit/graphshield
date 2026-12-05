# GraphShield

Explainable graph-based fraud detection and investigation on the Elliptic Bitcoin dataset,
using Neo4j, Graph Data Science, XGBoost, FastAPI and React.

**Project question:** *Does graph context improve fraud detection?* A leakage-aware
evaluation, plus a graph-powered investigation tool.

![Dashboard](docs/images/dashboard.png)

## Key results
| Model (XGBoost) | Test PR-AUC (steps 35–49) |
|---|---|
| A: original transaction features | 0.800 |
| B: + leakage-safe neighbour risk | **0.806** |
| B: + structural graph features only | 0.801 |

- Neighbour-risk features gave a **small but statistically reliable** gain:
  +0.006 PR-AUC (95% CI +0.001 to +0.013, step-level bootstrap). Structural features added nothing.
- WCC size *looked* like the best graph feature, but each time step is exactly one connected
  component, so it encoded the time step (a temporal shortcut). It was excluded. Louvain had the same problem.
- **Regime change:** recall is ~86% on steps 35–42 and ~2% on steps 43–49 for every model.
  No feature fixes this; it needs monitoring and retraining.
- **5,505 unlabelled transactions** are scored high-risk: new investigation leads.

## Architecture
```mermaid
flowchart LR
  subgraph Pipeline["Offline pipeline (scripts/run_pipeline.py)"]
    RAW[Elliptic CSVs] --> PREP[prepare_data]
    PREP --> LOAD[load_graph]
    LOAD --> NEO[(Neo4j + GDS)]
    NEO --> GDS[gds_features<br/>degree · PageRank · WCC · Louvain]
    GDS --> NEO
    NEO --> EXP[export_features]
    EXP --> NR[neighbour_risk<br/>out-of-fold XGBoost]
    PREP --> NR
    NR --> TRAIN[train_final]
    TRAIN --> SCORE[score_all]
    SCORE -->|riskScore, riskBand| NEO
  end
  subgraph App["Application (Docker Compose)"]
    UI[React + Cytoscape<br/>served by nginx] -->|/api| API[FastAPI]
    API -->|Cypher| NEO
    API --> MODEL[[XGBoost model<br/>SHAP explanations]]
  end
```

## Design decisions
- `knownClass` (confirmed) and `riskScore` (predicted) are always kept separate.
- `knownClass` is a property, not a node label, so it never enters a GDS projection by accident.
- Time-based split: train 1–34, threshold from 30–34, test 35–49, touched once.
- Neighbour labels can't be used at prediction time (0 cross-step edges, so test neighbours
  are unlabelled), so the graph signal comes from out-of-fold *predicted* neighbour risk.
- Training-period scores are flagged as in-sample in the API and UI.

## Case study: why model errors cluster
<!-- 67657844 (caught) vs 72338353 (missed, 3 of 5 neighbours confirmed illicit) -->

## Quick start (Docker)
1. Install Docker Desktop. Create `.env` from `.env.example` and set `NEO4J_PASSWORD`.
2. Download the dataset into `data/raw/`:
   `kaggle datasets download -d ellipticco/elliptic-data-set -p data/raw --unzip`
3. `docker compose up -d neo4j`
4. `docker compose --profile pipeline run --rm pipeline`
5. `docker compose up -d --build api frontend`
6. Open http://localhost:8080 (dashboard) · http://localhost:8000/docs (API)

## Local development
<!-- venv, pip install -r requirements.txt, uvicorn, npm run dev -->

## Tests
`pytest -m "not integration"` (unit) · `pytest` (all; needs the loaded database)

## Project structure
<!-- tree of the main folders, one line each -->

## Limitations
- Features are anonymised, so explanations can name feature groups but not business meaning.
- One test period; the threshold comes from a small validation window (5 steps).
- Confirmed labels in the test period are hindsight; a real deployment would get them only after investigation.
- No authentication on the API (local demo only).

## Future work
- Drift monitoring and scheduled retraining for regime changes
- Feedback loop: investigator-confirmed labels as new features
- Comparison with graph neural networks

## Data
Elliptic Data Set (Kaggle). The data is not redistributed in this repo.