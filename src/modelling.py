"""Reproducible Ridge modelling, controlled extensions, and chronological backtesting.

Maintains two strictly separated tracks:
1. Original Reproducibility Track: exact four configurations from the saved
   notebook (Baseline, Exposure_Aware, Synchronisation_Aware, Family_Aware)
   evaluated on the identical chronological test split (2018–2024; 21 rows per
   sector, 42 total) and compared transparently against the saved evidence CSVs.
2. Controlled Extensions Track: small, hypothesis-driven feature additions
   (energy volatility, lagged disruption persistence, co-occurrence rate,
   4-bucket GSR) plus expanding-window chronological backtesting and empirical
   (uncalibrated) residual uncertainty intervals.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import (
    EVALUATED_SECTORS,
    MODEL_TEST_START_YEAR,
    MODEL_TRAIN_END_YEAR,
    ORIGINAL_EVIDENCE_DIR,
)

# Original four model configurations (exact feature names from Steps 64 & 82/83)
ORIGINAL_MODEL_SPECS: dict[str, list[str]] = {
    "Baseline": ["Previous_{sector}_Growth"],
    "Exposure_Aware": [
        "Previous_{sector}_Growth",
        "Previous_Energy_Dependency",
        "Previous_Year_Shocks",
    ],
    "Synchronisation_Aware": [
        "Previous_{sector}_Growth",
        "Previous_Energy_Dependency",
        "Previous_Year_Shocks",
        "Previous_Year_Multi_Shocks",
        "Previous_Year_Average_Shocks",
    ],
    "Family_Aware": [
        "Previous_{sector}_Growth",
        "Previous_Energy_Dependency",
        "Previous_Year_Shocks",
        "Previous_Oil_Shock_Months",
        "Previous_Gas_Shock_Months",
        "Previous_Coal_Shock_Months",
        "Previous_Multi_Family_Shock_Months",
        "Previous_All_3_Family_Shock_Months",
    ],
}

# Controlled extensions (kept parsimonious due to n=48 train rows per sector)
EXTENSION_MODEL_SPECS: dict[str, list[str]] = {
    "Ext_Volatility_Aware": [
        "Previous_{sector}_Growth",
        "Previous_Energy_Dependency",
        "Previous_Year_Energy_Volatility",
    ],
    "Ext_Persistence_Aware": [
        "Previous_{sector}_Growth",
        "Previous_Energy_Dependency",
        "Previous_Year_Shocks",
        "Previous_Year_Shock_Persistence",
        "Lag2_Year_Shocks",
    ],
    "Ext_Cooccurrence_4Bucket": [
        "Previous_{sector}_Growth",
        "Previous_Energy_Dependency",
        "Previous_Year_Mean_4Bucket_GSR",
        "Previous_Year_Cooccurrence_Rate",
    ],
}


def build_ridge_pipeline(
    numeric_features: list[str],
    categorical_features: list[str] | None = None,
    alpha: float = 1.0,
) -> Pipeline:
    """Create a leakage-safe sklearn Pipeline matching the original notebook."""
    cat_cols = categorical_features or ["Country"]
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numeric",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                numeric_features,
            ),
            (
                "categorical",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("encoder", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                cat_cols,
            ),
        ]
    )
    return Pipeline(
        [
            ("preprocessor", preprocessor),
            ("regressor", Ridge(alpha=alpha)),
        ]
    )


def evaluate_model_suite(
    model_panel: pd.DataFrame,
    model_specs: dict[str, list[str]],
    track_label: str,
    train_end_year: int = MODEL_TRAIN_END_YEAR,
    test_start_year: int = MODEL_TEST_START_YEAR,
    alpha: float = 1.0,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Fit and evaluate a suite of Ridge models on the chronological holdout split.

    Returns:
        overall_df: Aggregate metrics across Agriculture + Manufacturing (n = 42).
        sector_df: Sector-level metrics (n = 21 per sector).
        predictions_df: Row-level actual, predicted, error, and uncalibrated
            empirical residual interval bounds computed from training residuals.
    """
    train = model_panel[model_panel["Year"] <= train_end_year].copy()
    test = model_panel[model_panel["Year"] >= test_start_year].copy()

    sector_rows: list[dict[str, Any]] = []
    pred_rows: list[dict[str, Any]] = []

    for sector in EVALUATED_SECTORS:
        target = f"{sector}_Growth"
        for model_name, raw_features in model_specs.items():
            num_features = [f.replace("{sector}", sector) for f in raw_features]
            cat_features = ["Country"]
            cols = num_features + cat_features

            pipe = build_ridge_pipeline(num_features, cat_features, alpha=alpha)
            pipe.fit(train[cols], train[target])

            y_train = train[target].to_numpy()
            train_pred = pipe.predict(train[cols])
            train_residuals = y_train - train_pred
            # Empirical (uncalibrated) in-sample residual spread — explicitly labelled!
            resid_q10 = float(np.quantile(train_residuals, 0.10))
            resid_q90 = float(np.quantile(train_residuals, 0.90))

            y_test = test[target].to_numpy()
            preds = pipe.predict(test[cols])
            errors = y_test - preds

            sector_rows.append(
                {
                    "Track": track_label,
                    "Sector": sector,
                    "Model": model_name,
                    "Alpha": alpha,
                    "Num_Numeric_Features": len(num_features),
                    "Train_Observations": len(train),
                    "Test_Observations": len(test),
                    "MAE": float(mean_absolute_error(y_test, preds)),
                    "RMSE": float(np.sqrt(mean_squared_error(y_test, preds))),
                    "R2": float(r2_score(y_test, preds)),
                    "Mean_Error": float(np.mean(errors)),
                    "Error_Std": float(np.std(errors)),
                }
            )

            for i in range(len(test)):
                pred_rows.append(
                    {
                        "Track": track_label,
                        "Country": test.iloc[i]["Country"],
                        "Country_Name": test.iloc[i]["Country_Name"],
                        "Year": int(test.iloc[i]["Year"]),
                        "Sector": sector,
                        "Model": model_name,
                        "Actual_Growth": float(y_test[i]),
                        "Predicted_Growth": float(preds[i]),
                        "Prediction_Error_Actual_Minus_Predicted": float(errors[i]),
                        "Absolute_Error": float(abs(errors[i])),
                        "Uncalibrated_P10_Bound": float(preds[i] + resid_q10),
                        "Uncalibrated_P90_Bound": float(preds[i] + resid_q90),
                    }
                )

    sector_df = pd.DataFrame(sector_rows)
    predictions_df = pd.DataFrame(pred_rows)

    overall_rows: list[dict[str, Any]] = []
    for model_name in model_specs:
        sub = predictions_df[predictions_df["Model"] == model_name]
        errs = sub["Prediction_Error_Actual_Minus_Predicted"].to_numpy()
        overall_rows.append(
            {
                "Track": track_label,
                "Model": model_name,
                "Alpha": alpha,
                "Test_Observations": len(sub),
                "MAE": float(np.mean(np.abs(errs))),
                "RMSE": float(np.sqrt(np.mean(errs**2))),
                "Mean_Error": float(np.mean(errs)),
                "R2": float(r2_score(sub["Actual_Growth"], sub["Predicted_Growth"])),
                "Empirical_80pct_Band_Hit_Rate": float(
                    (
                        (sub["Actual_Growth"] >= sub["Uncalibrated_P10_Bound"])
                        & (sub["Actual_Growth"] <= sub["Uncalibrated_P90_Bound"])
                    ).mean()
                ),
            }
        )
    overall_df = pd.DataFrame(overall_rows)
    return overall_df, sector_df, predictions_df


def compute_paired_comparisons(
    predictions_df: pd.DataFrame,
    pairs: list[tuple[str, str]],
) -> pd.DataFrame:
    """Compute matched-observation MAE improvement (positive means candidate beats reference)."""
    rows: list[dict[str, Any]] = []
    for ref_model, cand_model in pairs:
        ref = predictions_df[predictions_df["Model"] == ref_model][
            ["Country", "Year", "Sector", "Absolute_Error"]
        ].rename(columns={"Absolute_Error": "Ref_AE"})
        cand = predictions_df[predictions_df["Model"] == cand_model][
            ["Country", "Year", "Sector", "Absolute_Error"]
        ].rename(columns={"Absolute_Error": "Cand_AE"})
        merged = ref.merge(cand, on=["Country", "Year", "Sector"], how="inner")
        if merged.empty:
            continue
        improvement = merged["Ref_AE"] - merged["Cand_AE"]
        wins = int((improvement > 0).sum())
        losses = int((improvement < 0).sum())
        ties = int((improvement == 0).sum())
        rows.append(
            {
                "Comparison": f"{ref_model}_vs_{cand_model}",
                "Reference_Model": ref_model,
                "Candidate_Model": cand_model,
                "Matched_Observations": len(merged),
                "Mean_Improvement_MAE": float(improvement.mean()),
                "Median_Improvement_MAE": float(improvement.median()),
                "Wins": wins,
                "Losses": losses,
                "Ties": ties,
                "Win_Rate_Percent": round(float(wins / len(merged) * 100.0), 2),
            }
        )
    return pd.DataFrame(rows)


def run_expanding_window_backtest(
    model_panel: pd.DataFrame,
    model_specs: dict[str, list[str]],
    min_train_end_year: int = 2012,
    alpha: float = 1.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chronological expanding-window 1-year-ahead backtest across identical test years."""
    years = sorted(model_panel["Year"].unique().tolist())
    test_years = [y for y in years if y > min_train_end_year]

    fold_rows: list[dict[str, Any]] = []
    for test_year in test_years:
        train = model_panel[model_panel["Year"] < test_year]
        test = model_panel[model_panel["Year"] == test_year]
        if len(train) < 15 or test.empty:
            continue
        for sector in EVALUATED_SECTORS:
            target = f"{sector}_Growth"
            for model_name, raw_features in model_specs.items():
                num_features = [f.replace("{sector}", sector) for f in raw_features]
                cols = num_features + ["Country"]
                pipe = build_ridge_pipeline(num_features, ["Country"], alpha=alpha)
                pipe.fit(train[cols], train[target])
                preds = pipe.predict(test[cols])
                errs = test[target].to_numpy() - preds
                for i in range(len(test)):
                    fold_rows.append(
                        {
                            "Test_Year": int(test_year),
                            "Train_End_Year": int(test_year - 1),
                            "Country": test.iloc[i]["Country"],
                            "Sector": sector,
                            "Model": model_name,
                            "Actual_Growth": float(test.iloc[i][target]),
                            "Predicted_Growth": float(preds[i]),
                            "Error": float(errs[i]),
                            "Absolute_Error": float(abs(errs[i])),
                        }
                    )

    folds_df = pd.DataFrame(fold_rows)
    if folds_df.empty:
        return folds_df, pd.DataFrame()

    summary_df = (
        folds_df.groupby("Model")
        .agg(
            Backtest_Observations=("Absolute_Error", "count"),
            MAE=("Absolute_Error", "mean"),
            RMSE=("Error", lambda e: float(np.sqrt(np.mean(np.square(e))))),
            Mean_Error=("Error", "mean"),
        )
        .sort_values("MAE")
        .reset_index()
    )
    return folds_df, summary_df


def run_rolling_window_backtest(
    model_panel: pd.DataFrame,
    model_specs: dict[str, list[str]],
    window_years: int = 10,
    alpha: float = 1.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chronological fixed rolling-window 1-year-ahead backtest across identical test years."""
    years = sorted(model_panel["Year"].unique().tolist())
    test_years = years[window_years:]

    fold_rows: list[dict[str, Any]] = []
    for test_year in test_years:
        train_years = [y for y in years if y < test_year][-window_years:]
        train = model_panel[model_panel["Year"].isin(train_years)]
        test = model_panel[model_panel["Year"] == test_year]
        if len(train) < 15 or test.empty:
            continue
        for sector in EVALUATED_SECTORS:
            target = f"{sector}_Growth"
            for model_name, raw_features in model_specs.items():
                num_features = [f.replace("{sector}", sector) for f in raw_features]
                cols = num_features + ["Country"]
                pipe = build_ridge_pipeline(num_features, ["Country"], alpha=alpha)
                pipe.fit(train[cols], train[target])
                preds = pipe.predict(test[cols])
                errs = test[target].to_numpy() - preds
                for i in range(len(test)):
                    fold_rows.append(
                        {
                            "Test_Year": int(test_year),
                            "Train_Start_Year": int(min(train_years)),
                            "Train_End_Year": int(max(train_years)),
                            "Window_Years": int(window_years),
                            "Country": test.iloc[i]["Country"],
                            "Sector": sector,
                            "Model": model_name,
                            "Actual_Growth": float(test.iloc[i][target]),
                            "Predicted_Growth": float(preds[i]),
                            "Error": float(errs[i]),
                            "Absolute_Error": float(abs(errs[i])),
                        }
                    )

    folds_df = pd.DataFrame(fold_rows)
    if folds_df.empty:
        return folds_df, pd.DataFrame()

    summary_df = (
        folds_df.groupby("Model")
        .agg(
            Backtest_Observations=("Absolute_Error", "count"),
            MAE=("Absolute_Error", "mean"),
            RMSE=("Error", lambda e: float(np.sqrt(np.mean(np.square(e))))),
            Mean_Error=("Error", "mean"),
        )
        .sort_values("MAE")
        .reset_index()
    )
    return folds_df, summary_df


def compare_against_saved_evidence(
    repro_overall: pd.DataFrame,
    repro_sector: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """Compare freshly recomputed metrics against original saved evidence CSVs."""
    saved_overall_path = ORIGINAL_EVIDENCE_DIR / "overall_model_performance.csv"
    saved_sector_path = ORIGINAL_EVIDENCE_DIR / "sector_model_performance.csv"

    saved_overall = (
        pd.read_csv(saved_overall_path)
        .drop_duplicates(subset=["Model"])
        .rename(
            columns={
                "MAE": "Saved_Evidence_MAE",
                "RMSE": "Saved_Evidence_RMSE",
                "Mean_Error": "Saved_Evidence_Mean_Error",
            }
        )
    )
    overall_cmp = repro_overall.merge(
        saved_overall[
            ["Model", "Saved_Evidence_MAE", "Saved_Evidence_RMSE", "Saved_Evidence_Mean_Error"]
        ],
        on="Model",
        how="left",
    )
    overall_cmp["MAE_Diff_Recomputed_Minus_Saved"] = (
        overall_cmp["MAE"] - overall_cmp["Saved_Evidence_MAE"]
    )
    overall_cmp["RMSE_Diff_Recomputed_Minus_Saved"] = (
        overall_cmp["RMSE"] - overall_cmp["Saved_Evidence_RMSE"]
    )

    saved_sector = (
        pd.read_csv(saved_sector_path)
        .drop_duplicates(subset=["Sector", "Model"])
        .rename(
            columns={
                "MAE": "Saved_Evidence_MAE",
                "RMSE": "Saved_Evidence_RMSE",
            }
        )
    )
    sector_cmp = repro_sector.merge(
        saved_sector[["Sector", "Model", "Saved_Evidence_MAE", "Saved_Evidence_RMSE"]],
        on=["Sector", "Model"],
        how="left",
    )
    sector_cmp["MAE_Diff_Recomputed_Minus_Saved"] = (
        sector_cmp["MAE"] - sector_cmp["Saved_Evidence_MAE"]
    )
    return {
        "overall_comparison": overall_cmp,
        "sector_comparison": sector_cmp,
    }


def run_modelling_suite(model_panel: pd.DataFrame) -> dict[str, Any]:
    """Run original reproducibility track, extensions track, and expanding/rolling backtests."""
    orig_overall, orig_sector, orig_preds = evaluate_model_suite(
        model_panel,
        ORIGINAL_MODEL_SPECS,
        track_label="Original_Reproducibility",
    )
    orig_paired = compute_paired_comparisons(
        orig_preds,
        pairs=[
            ("Baseline", "Exposure_Aware"),
            ("Baseline", "Synchronisation_Aware"),
            ("Baseline", "Family_Aware"),
            ("Exposure_Aware", "Synchronisation_Aware"),
            ("Exposure_Aware", "Family_Aware"),
        ],
    )
    evidence_cmp = compare_against_saved_evidence(orig_overall, orig_sector)

    ext_overall, ext_sector, ext_preds = evaluate_model_suite(
        model_panel,
        EXTENSION_MODEL_SPECS,
        track_label="Controlled_Extension",
    )
    combined_overall = pd.concat([orig_overall, ext_overall], ignore_index=True)
    combined_sector = pd.concat([orig_sector, ext_sector], ignore_index=True)
    combined_preds = pd.concat([orig_preds, ext_preds], ignore_index=True)

    ext_paired = compute_paired_comparisons(
        combined_preds,
        pairs=[
            ("Baseline", "Ext_Volatility_Aware"),
            ("Baseline", "Ext_Persistence_Aware"),
            ("Baseline", "Ext_Cooccurrence_4Bucket"),
        ],
    )

    all_specs = {**ORIGINAL_MODEL_SPECS, **EXTENSION_MODEL_SPECS}
    bt_folds, bt_summary = run_expanding_window_backtest(
        model_panel, all_specs, min_train_end_year=2012
    )
    roll_folds, roll_summary = run_rolling_window_backtest(
        model_panel, all_specs, window_years=10
    )

    return {
        "original_overall": orig_overall,
        "original_sector": orig_sector,
        "original_predictions": orig_preds,
        "original_paired": orig_paired,
        "evidence_overall_comparison": evidence_cmp["overall_comparison"],
        "evidence_sector_comparison": evidence_cmp["sector_comparison"],
        "extension_overall": ext_overall,
        "extension_sector": ext_sector,
        "extension_predictions": ext_preds,
        "extension_paired": ext_paired,
        "combined_overall": combined_overall,
        "combined_sector": combined_sector,
        "combined_predictions": combined_preds,
        "backtest_folds": bt_folds,
        "backtest_summary": bt_summary,
        "rolling_backtest_folds": roll_folds,
        "rolling_backtest_summary": roll_summary,
    }
