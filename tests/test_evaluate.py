"""Unit tests for shoreline.evaluate."""
import numpy as np

from shoreline import evaluate


def test_confusion_and_classification_metrics():
    # TP=90, FN=5, FP=10, TN=95 -> OA=0.925, P=0.900, R=0.947, F1=0.923, kappa=0.850
    y_true = np.array([True] * 95 + [False] * 105)
    y_pred = np.array([True] * 90 + [False] * 5 + [True] * 10 + [False] * 95)

    cm = evaluate.confusion(y_true, y_pred)
    assert cm[0, 0] == 90
    assert cm[0, 1] == 5
    assert cm[1, 0] == 10
    assert cm[1, 1] == 95

    metrics = evaluate.classification_metrics(cm)
    assert abs(metrics["overall_accuracy"] - 0.925) < 1e-3
    assert abs(metrics["precision"] - 0.900) < 1e-3
    assert abs(metrics["recall"] - 0.947) < 1e-3
    assert abs(metrics["f1"] - 0.923) < 1e-3
    assert abs(metrics["kappa"] - 0.850) < 1e-3
    assert abs(metrics["iou"] - (90.0 / 105.0)) < 1e-6


def test_edge_precision_recall_and_shoreline_errors():
    ref = np.zeros((20, 20), dtype=bool)
    ref[:, 10] = True
    pred = np.zeros((20, 20), dtype=bool)
    pred[:, 11] = True
    edge_res = evaluate.edge_precision_recall(pred, ref, tolerance_px=1.5)
    assert abs(edge_res["precision"] - 1.0) < 1e-6
    assert abs(edge_res["recall"] - 1.0) < 1e-6

    dists = np.array([10.0, -10.0, 10.0, -10.0])
    err = evaluate.shoreline_errors(dists)
    assert abs(err["bias_m"] - 0.0) < 1e-9
    assert abs(err["rmse_m"] - 10.0) < 1e-9
    assert abs(err["ce90_m"] - 16.449) < 1e-3


def test_uncertainty_and_monte_carlo():
    e_total = evaluate.uncertainty_budget(3.0, 4.0, 0.0)
    assert abs(e_total - 5.0) < 1e-9

    nsm = np.full(30, -80.0)
    mc = evaluate.monte_carlo_epr_uncertainty(nsm, error_start_m=5.0, error_end_m=5.0, years_between=10.0, n_runs=500)
    assert abs(mc["mean_epr_m_per_year"] - (-8.0)) < 0.2
    assert mc["ci_95_low"] < mc["mean_epr_m_per_year"] < mc["ci_95_high"]
