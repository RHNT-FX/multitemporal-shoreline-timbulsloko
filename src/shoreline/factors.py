"""Optional factor-analysis helpers (Proposal 6.7): regression, VIF, PCA, and RF importance.

Note (Brief Rules): This stage is optional/bonus and should only be interpreted once the 7 core
pipeline stages and transect factor table are complete.
"""
import numpy as np
import pandas as pd
from sklearn import decomposition
from sklearn import ensemble
from sklearn import preprocessing
import statsmodels.api as sm
from statsmodels.stats import outliers_influence


def compute_vif(features_df: pd.DataFrame) -> pd.DataFrame:
    """Compute Variance Inflation Factor (VIF) for each explanatory variable.

    Inputs:
        features_df: DataFrame of numeric predictor columns (without missing values).

    Returns:
        DataFrame with columns feature and vif.
    """
    clean_df = features_df.dropna().astype(float)
    if len(clean_df) < 3:
        raise ValueError("Need at least 3 complete rows to compute VIF")

    x_with_const = sm.add_constant(clean_df.values)
    column_names = list(clean_df.columns)
    vif_rows = []

    for col_idx, col_name in enumerate(column_names):
        # Index + 1 because index 0 in x_with_const is the intercept column
        vif_val = outliers_influence.variance_inflation_factor(x_with_const, col_idx + 1)
        vif_rows.append({"feature": col_name, "vif": float(vif_val)})

    return pd.DataFrame(vif_rows)


def multiple_linear_regression_epr(features_df: pd.DataFrame, target_epr: pd.Series) -> dict:
    """Fit OLS multiple linear regression explaining EPR from coastal factor variables.

    Inputs:
        features_df: DataFrame of numeric predictors per transect/segment.
        target_epr: Series of EPR (m/yr) values aligned with features_df.

    Returns:
        Dictionary with r_squared, adj_r_squared, f_pvalue, and coefficients_table (DataFrame).
    """
    combined = features_df.copy()
    combined["_target_epr"] = target_epr.values
    combined = combined.dropna()
    if len(combined) < 5:
        raise ValueError("Need at least 5 complete rows for multiple linear regression")

    y_vals = combined["_target_epr"].astype(float)
    x_df = combined.drop(columns=["_target_epr"]).astype(float)
    x_with_const = sm.add_constant(x_df)

    # sm.OLS fits ordinary least squares regression with full statistical summary
    model = sm.OLS(y_vals, x_with_const).fit()
    coef_table = pd.DataFrame({
        "variable": list(model.params.index),
        "coef": [float(v) for v in model.params.values],
        "std_err": [float(v) for v in model.bse.values],
        "p_value": [float(v) for v in model.pvalues.values],
    })

    return {
        "r_squared": float(model.rsquared),
        "adj_r_squared": float(model.rsquared_adj),
        "f_pvalue": float(model.f_pvalue),
        "coefficients_table": coef_table,
    }


def run_pca_summary(features_df: pd.DataFrame, n_components: int = 2) -> dict:
    """Standardise predictors and compute PCA loadings and explained variance (Proposal 6.7)."""
    clean_df = features_df.dropna().astype(float)
    if len(clean_df) < 3:
        raise ValueError("Need at least 3 complete rows for PCA")

    scaler = preprocessing.StandardScaler()
    scaled_x = scaler.fit_transform(clean_df.values)

    k = min(int(n_components), clean_df.shape[1], clean_df.shape[0])
    pca_model = decomposition.PCA(n_components=k)
    scores = pca_model.fit_transform(scaled_x)

    pc_names = [f"PC{idx + 1}" for idx in range(k)]
    loadings_df = pd.DataFrame(pca_model.components_.T, index=clean_df.columns, columns=pc_names)

    return {
        "explained_variance_ratio": [float(v) for v in pca_model.explained_variance_ratio_],
        "loadings": loadings_df,
        "scores": scores,
    }


def rf_feature_importance(features_df: pd.DataFrame, target_epr: pd.Series,
                          seed: int = 2026) -> pd.DataFrame:
    """Compute Random Forest regressor permutation/impurity feature importances for EPR."""
    combined = features_df.copy()
    combined["_target_epr"] = target_epr.values
    combined = combined.dropna()
    if len(combined) < 5:
        raise ValueError("Need at least 5 complete rows for Random Forest feature importance")

    y_vals = combined["_target_epr"].astype(float).values
    x_df = combined.drop(columns=["_target_epr"]).astype(float)

    rf_model = ensemble.RandomForestRegressor(n_estimators=100, random_state=int(seed))
    rf_model.fit(x_df.values, y_vals)

    rows = []
    for idx, col_name in enumerate(x_df.columns):
        rows.append({
            "feature": col_name,
            "importance": float(rf_model.feature_importances_[idx]),
        })

    result_df = pd.DataFrame(rows).sort_values("importance", ascending=False).reset_index(drop=True)
    return result_df
