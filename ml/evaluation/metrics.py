"""Threshold selection and evaluation metrics for the imbalanced fraud task."""
import numpy as np
from sklearn.metrics import (
    average_precision_score, confusion_matrix, f1_score,
    precision_recall_curve, precision_score, recall_score, roc_auc_score,
)


def best_f1_threshold(y_true, scores) -> float:
    """Threshold that maximises F1 for the illicit class (use on VALIDATION data only)."""
    precision, recall, thresholds = precision_recall_curve(y_true, scores)
    f1 = 2 * precision * recall / (precision + recall + 1e-12)
    # the last precision/recall pair has no threshold
    return float(thresholds[np.argmax(f1[:-1])])


def compute_metrics(y_true, scores, threshold: float) -> dict:
    pred = (scores >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {
        "pr_auc":    float(average_precision_score(y_true, scores)),
        "roc_auc":   float(roc_auc_score(y_true, scores)),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall":    float(recall_score(y_true, pred, zero_division=0)),
        "f1":        float(f1_score(y_true, pred, zero_division=0)),
        "threshold": threshold,
        "tp": float(tp), "fp": float(fp), "fn": float(fn), "tn": float(tn),
    }