# GraphShield

Explainable graph-based financial fraud detection and investigation platform
built on the Elliptic Bitcoin dataset, Neo4j, graph analytics and machine learning.

## Status
Phase 1 — Dataset exploration (in progress)

## Setup
1. Create and activate a virtual environment
2. `pip install -r requirements.txt`
3. Download the Elliptic dataset into `data/raw/` (see below)

## Data
The dataset is not committed to this repo. Download it from Kaggle:
`kaggle datasets download -d ellipticco/elliptic-data-set -p data/raw --unzip`