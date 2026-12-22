"""Accuracy checks and the uncertainty budget. Owner: M4.

See docs/03_EVALUATION_ANALYSIS.md for what each number means and how it is reported.
"""
import math

import numpy as np
from scipy import ndimage
from scipy import stats


def confusion(true_labels: np.ndarray, predicted_labels: np.ndarray) -> np.ndarray:
    """2 x 2 confusion matrix with water as the positive class.

    Inputs:
        true_labels: True = water, from the labelled baseline points.
        predicted_labels: True = water, our mask read at the same points.

    Returns:
        [[TP, FN],
         [FP, TN]]
        TP = water called water, FN = water called land,
        FP = land called water, TN = land called land.
    """
    if true_labels.shape != predicted_labels.shape:
        raise ValueError(f"Shapes must match: {true_labels.shape} vs {predicted_labels.shape}")

    y_true = true_labels.astype(bool)
    y_pred = predicted_labels.astype(bool)

    tp = int(np.sum(y_true & y_pred))
    fn = int(np.sum(y_true & (~y_pred)))
    fp = int(np.sum((~y_true) & y_pred))
    tn = int(np.sum((~y_true) & (~y_pred)))

    return np.array([[tp, fn], [fp, tn]], dtype=np.int64)


def classification_metrics(confusion_matrix: np.ndarray) -> dict:
    """Accuracy numbers from a confusion matrix.

    Returns a dictionary with:
        overall_accuracy, accuracy_ci_95, precision, recall, f1, iou, kappa.
    Check: TP 90, FP 10, FN 5, TN 95 -> accuracy 0.925, precision 0.900, recall 0.947,
    f1 0.923, kappa 0.850.
    """
    tp = float(confusion_matrix[0, 0])
    fn = float(confusion_matrix[0, 1])
    fp = float(confusion_matrix[1, 0])
    tn = float(confusion_matrix[1, 1])
    total = tp + fn + fp + tn

    if total <= 0.0:
        raise ValueError("confusion_matrix has zero total samples")

    overall_accuracy = (tp + tn) / total
    accuracy_ci_95 = 1.96 * math.sqrt(overall_accuracy * (1.0 - overall_accuracy) / total)

    if (tp + fp) > 0.0:
        precision = tp / (tp + fp)
    else:
        precision = 0.0

    if (tp + fn) > 0.0:
        recall = tp / (tp + fn)
    else:
        recall = 0.0

    if (precision + recall) > 0.0:
        f1 = 2.0 * precision * recall / (precision + recall)
    else:
        f1 = 0.0

    union = tp + fp + fn
    if union > 0.0:
        iou = tp / union
    else:
        iou = 0.0

    # Cohen's kappa directly from confusion matrix counts
    p_observed = overall_accuracy
    p_true_water = (tp + fn) / total
    p_pred_water = (tp + fp) / total
    p_true_land = (fp + tn) / total
    p_pred_land = (fn + tn) / total
    p_expected = p_true_water * p_pred_water + p_true_land * p_pred_land

    if (1.0 - p_expected) > 1e-12:
        kappa = (p_observed - p_expected) / (1.0 - p_expected)
    else:
        kappa = 0.0

    return {
        "overall_accuracy": float(overall_accuracy),
        "accuracy_ci_95": float(accuracy_ci_95),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "iou": float(iou),
        "kappa": float(kappa),
    }


def cohen_kappa(labels_first: np.ndarray, labels_second: np.ndarray) -> float:
    """Cohen's kappa: agreement between two sets of labels, corrected for agreement by chance.

    kappa = (observed_agreement - chance_agreement) / (1 - chance_agreement)
    Used for the two annotators (50 shared points) and for map vs reference.
    """
    if len(labels_first) != len(labels_second):
        raise ValueError("Label arrays must have the same length")
    if len(labels_first) == 0:
        raise ValueError("Label arrays cannot be empty")

    unique_labels = []
    for val in labels_first:
        if val not in unique_labels:
            unique_labels.append(val)
    for val in labels_second:
        if val not in unique_labels:
            unique_labels.append(val)

    total = float(len(labels_first))
    observed_matches = 0
    for idx in range(len(labels_first)):
        if labels_first[idx] == labels_second[idx]:
            observed_matches = observed_matches + 1
    observed_agreement = float(observed_matches) / total

    chance_agreement = 0.0
    for category in unique_labels:
        count_first = 0
        count_second = 0
        for idx in range(len(labels_first)):
            if labels_first[idx] == category:
                count_first = count_first + 1
            if labels_second[idx] == category:
                count_second = count_second + 1
        chance_agreement = chance_agreement + (float(count_first) / total) * (float(count_second) / total)

    if (1.0 - chance_agreement) <= 1e-12:
        if observed_agreement >= 1.0 - 1e-12:
            return 1.0
        return 0.0
    return float((observed_agreement - chance_agreement) / (1.0 - chance_agreement))


def edge_precision_recall(predicted_edge_mask: np.ndarray, reference_edge_mask: np.ndarray,
                          tolerance_px: float = 1.5) -> dict:
    """Precision, recall, and F1 of detected boundary pixels within tolerance_px (Sub-CPMK-7).

    Inputs:
        predicted_edge_mask: boolean mask of predicted edge/contour pixels.
        reference_edge_mask: boolean mask of reference shoreline pixels.
        tolerance_px: matching distance in pixels (default 1.5 px).

    Returns:
        Dictionary with precision, recall, f1, predicted_pixels, reference_pixels.
    """
    pred_bool = predicted_edge_mask.astype(bool)
    ref_bool = reference_edge_mask.astype(bool)
    pred_count = int(np.sum(pred_bool))
    ref_count = int(np.sum(ref_bool))

    if pred_count == 0 or ref_count == 0:
        return {
            "precision": 0.0,
            "recall": 0.0,
            "f1": 0.0,
            "predicted_pixels": pred_count,
            "reference_pixels": ref_count,
        }

    # ndimage.distance_transform_edt gives pixel distance from each pixel to nearest True pixel
    dist_to_ref = ndimage.distance_transform_edt(~ref_bool)
    dist_to_pred = ndimage.distance_transform_edt(~pred_bool)

    matched_pred = int(np.sum(dist_to_ref[pred_bool] <= float(tolerance_px)))
    matched_ref = int(np.sum(dist_to_pred[ref_bool] <= float(tolerance_px)))

    precision = float(matched_pred) / float(pred_count)
    recall = float(matched_ref) / float(ref_count)
    if (precision + recall) > 0.0:
        f1 = 2.0 * precision * recall / (precision + recall)
    else:
        f1 = 0.0

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "predicted_pixels": pred_count,
        "reference_pixels": ref_count,
    }


def shoreline_errors(signed_distances_m: np.ndarray, ce90_factor: float = 1.6449) -> dict:
    """Error numbers for extracted shoreline minus reference shoreline, along the transects.

    Returns a dictionary with:
        bias_m (mean signed distance; positive = extracted line is too far seaward),
        mae_m (mean absolute distance), rmse_m (root mean square), p95_m (95th percentile),
        ce90_m (90% circular/linear horizontal error = ce90_factor * rmse_m).
    """
    valid = signed_distances_m[np.isfinite(signed_distances_m)].astype(np.float64)
    if len(valid) == 0:
        raise ValueError("signed_distances_m contains no finite values")

    abs_errors = np.abs(valid)
    bias_m = float(np.mean(valid))
    mae_m = float(np.mean(abs_errors))
    rmse_m = float(np.sqrt(np.mean(valid * valid)))
    p95_m = float(np.percentile(abs_errors, 95))
    ce90_m = float(ce90_factor) * rmse_m

    return {
        "bias_m": bias_m,
        "mae_m": mae_m,
        "rmse_m": rmse_m,
        "p95_m": p95_m,
        "ce90_m": ce90_m,
    }


def tide_error(tide_difference_m: float, tan_beta: float) -> float:
    """How far the waterline moves sideways because of a tide difference, in metres.

    = |tide_difference_m| / tan_beta, where tan_beta is the slope of the mudflat.
    """
    if tan_beta <= 0.0:
        raise ValueError(f"tan_beta must be positive, got {tan_beta}")
    return float(abs(tide_difference_m) / float(tan_beta))


def uncertainty_budget(position_error_m: float, registration_error_m: float,
                       tide_error_m: float) -> float:
    """Total shoreline uncertainty E = sqrt(position^2 + registration^2 + tide^2), in metres."""
    total_sq = (
        float(position_error_m) ** 2
        + float(registration_error_m) ** 2
        + float(tide_error_m) ** 2
    )
    return float(math.sqrt(total_sq))


def epr_uncertainty(error_start_m: float, error_end_m: float, years_between: float) -> float:
    """Uncertainty of the EPR rate = sqrt(error_start^2 + error_end^2) / years_between, in m/yr."""
    if years_between <= 0.0:
        raise ValueError(f"years_between must be positive, got {years_between}")
    return float(math.sqrt(float(error_start_m) ** 2 + float(error_end_m) ** 2) / float(years_between))


def significant_change(nsm_m: np.ndarray, error_start_m: float, error_end_m: float) -> np.ndarray:
    """True for transects whose change is bigger than the uncertainty.

    significant = |NSM| > sqrt(error_start^2 + error_end^2)
    """
    threshold_m = math.sqrt(float(error_start_m) ** 2 + float(error_end_m) ** 2)
    return np.abs(nsm_m) > threshold_m


def monte_carlo_epr_uncertainty(nsm_m: np.ndarray, error_start_m: float, error_end_m: float,
                                years_between: float, n_runs: int = 1000,
                                seed: int = 2026) -> dict:
    """Monte Carlo simulation of EPR uncertainty from normally distributed endpoint errors.

    Inputs:
        nsm_m: 1-D array of measured NSM values per transect.
        error_start_m, error_end_m: 1-sigma shoreline position uncertainties (m).
        years_between: time span in years.
        n_runs: number of Monte Carlo iterations (default 1000).
        seed: random seed (default 2026).

    Returns:
        Dictionary with mean_epr_m_per_year, ci_95_low, ci_95_high, std_epr.
    """
    valid_nsm = nsm_m[np.isfinite(nsm_m)].astype(np.float64)
    if len(valid_nsm) == 0:
        raise ValueError("nsm_m contains no finite values")
    if years_between <= 0.0:
        raise ValueError(f"years_between must be positive, got {years_between}")

    rng = np.random.default_rng(int(seed))
    mean_eprs = np.empty(int(n_runs), dtype=np.float64)

    for run_idx in range(int(n_runs)):
        noise_start = rng.normal(0.0, float(error_start_m), size=len(valid_nsm))
        noise_end = rng.normal(0.0, float(error_end_m), size=len(valid_nsm))
        simulated_nsm = valid_nsm + (noise_end - noise_start)
        mean_eprs[run_idx] = float(np.mean(simulated_nsm)) / float(years_between)

    return {
        "mean_epr_m_per_year": float(np.mean(mean_eprs)),
        "std_epr": float(np.std(mean_eprs)),
        "ci_95_low": float(np.percentile(mean_eprs, 2.5)),
        "ci_95_high": float(np.percentile(mean_eprs, 97.5)),
    }


def cross_sensor_agreement(values_landsat: np.ndarray, values_s2: np.ndarray) -> dict:
    """Compare near-same-date Landsat vs Sentinel-2 measurements (Experiment E8 + Proposal 6.6).

    Inputs:
        values_landsat, values_s2: paired transect distances or NSM values (m).

    Returns:
        Dictionary with count, bias_m, rmse_m, pearson_r, pearson_p,
        loa_low_m, loa_high_m (Bland-Altman 95% limits), paired_t_p.
    """
    valid = np.isfinite(values_landsat) & np.isfinite(values_s2)
    ls = values_landsat[valid].astype(np.float64)
    s2 = values_s2[valid].astype(np.float64)
    if len(ls) < 2:
        raise ValueError("Need at least 2 valid paired transects for cross-sensor agreement")

    diff = ls - s2
    bias_m = float(np.mean(diff))
    std_diff = float(np.std(diff, ddof=1))
    rmse_m = float(np.sqrt(np.mean(diff * diff)))
    loa_low_m = bias_m - 1.96 * std_diff
    loa_high_m = bias_m + 1.96 * std_diff

    # stats.pearsonr measures linear correlation; stats.ttest_rel tests paired mean difference
    pearson_r, pearson_p = stats.pearsonr(ls, s2)
    _, paired_t_p = stats.ttest_rel(ls, s2)

    return {
        "count": int(len(ls)),
        "bias_m": bias_m,
        "rmse_m": rmse_m,
        "std_diff_m": std_diff,
        "loa_low_m": float(loa_low_m),
        "loa_high_m": float(loa_high_m),
        "pearson_r": float(pearson_r),
        "pearson_p": float(pearson_p),
        "paired_t_p": float(paired_t_p),
    }
