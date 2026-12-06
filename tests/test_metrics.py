import numpy as np
import pytest

from ml.evaluation.metrics import best_f1_threshold, compute_metrics


def test_perfect_separation_gives_perfect_scores():
    y = np.array([0, 0, 0, 1, 1])
    scores = np.array([0.1, 0.2, 0.3, 0.8, 0.9])
    m = compute_metrics(y, scores, threshold=0.5)
    assert m["pr_auc"] == pytest.approx(1.0)
    assert m["f1"] == pytest.approx(1.0)
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == (2, 0, 0, 3)


def test_best_threshold_separates_classes():
    y = np.array([0, 0, 0, 1, 1])
    scores = np.array([0.1, 0.2, 0.3, 0.8, 0.9])
    t = best_f1_threshold(y, scores)
    assert 0.3 < t <= 0.8


def test_threshold_controls_predictions():
    y = np.array([0, 1, 1])
    scores = np.array([0.4, 0.6, 0.9])
    assert compute_metrics(y, scores, threshold=0.95)["recall"] == 0
    assert compute_metrics(y, scores, threshold=0.5)["recall"] == 1