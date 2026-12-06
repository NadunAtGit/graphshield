"""Identify a trained model file exactly, so scores and explanations can be matched to it."""
import hashlib
from pathlib import Path


def model_fingerprint(path: Path) -> str:
    """First 12 hex chars of the file's SHA-256: changes whenever the model changes."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def model_tag(meta: dict, path: Path) -> str:
    """e.g. 'xgb_b_risk@1.0.0+3fa9c2d1e8b7' - name, version and exact file fingerprint."""
    return f"{meta['model_name']}@{meta['model_version']}+{model_fingerprint(path)}"
