"""Reusable trained model registry, persistence, coefficient diagnostics,
observed-input 2025 out-of-sample estimation, and explicit scenario prediction.

Every prediction returned by this module comes strictly from a real fitted
scikit-learn Ridge(alpha=1.0) Pipeline. Future actual outcomes are never invented.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline

from src.config import (
    COUNTRIES,
    EVALUATED_SECTORS,
    MODEL_TRAIN_END_YEAR,
    OUTPUTS_DIR,
)
from src.modelling import (
    EXTENSION_MODEL_SPECS,
    ORIGINAL_MODEL_SPECS,
    build_ridge_pipeline,
)

MODELS_DIR = OUTPUTS_DIR / "models"


def get_all_model_specs() -> dict[str, list[str]]:
    """Return both original reproducibility and controlled extension specs."""
    return {**ORIGINAL_MODEL_SPECS, **EXTENSION_MODEL_SPECS}


def fit_model_bundle(
    model_panel: pd.DataFrame,
    train_end_year: int | None = None,
    alpha: float = 1.0,
) -> dict[tuple[str, str], dict[str, Any]]:
    """Fit and bundle Ridge pipelines for all (sector, model_name) pairs.

    Args:
        model_panel: Leakage-safe integrated annual panel (2002–2024).
        train_end_year: Optional cutoff year (e.g., 2017 for holdout models,
            None to fit on full available panel 2002–2024 for forward scenarios).
        alpha: Ridge regularization strength (1.0 in original research).
    """
    if train_end_year is not None:
        train = model_panel[model_panel["Year"] <= train_end_year].copy()
        period_label = f"{int(train['Year'].min())}-{int(train['Year'].max())}"
    else:
        train = model_panel.copy()
        period_label = f"{int(train['Year'].min())}-{int(train['Year'].max())}"

    all_specs = get_all_model_specs()
    bundle: dict[tuple[str, str], dict[str, Any]] = {}

    for sector in EVALUATED_SECTORS:
        target = f"{sector}_Growth"
        for model_name, raw_features in all_specs.items():
            num_features = [f.replace("{sector}", sector) for f in raw_features]
            cat_features = ["Country"]
            cols = num_features + cat_features

            pipe = build_ridge_pipeline(num_features, cat_features, alpha=alpha)
            pipe.fit(train[cols], train[target])

            train_preds = pipe.predict(train[cols])
            train_resid = train[target].to_numpy() - train_preds

            bundle[(sector, model_name)] = {
                "pipeline": pipe,
                "sector": sector,
                "model_name": model_name,
                "track": (
                    "Original_Reproducibility"
                    if model_name in ORIGINAL_MODEL_SPECS
                    else "Controlled_Extension"
                ),
                "numeric_features": num_features,
                "categorical_features": cat_features,
                "target": target,
                "alpha": alpha,
                "train_period": period_label,
                "train_rows": int(len(train)),
                "resid_p10": float(np.quantile(train_resid, 0.10)),
                "resid_p90": float(np.quantile(train_resid, 0.90)),
                "train_mae": float(mean_absolute_error(train[target], train_preds)),
                "train_rmse": float(np.sqrt(mean_squared_error(train[target], train_preds))),
            }
    return bundle


def save_model_bundle(
    bundle: dict[tuple[str, str], dict[str, Any]],
    subdir: str = "holdout_2002_2017",
    out_dir: Path = MODELS_DIR,
) -> Path:
    """Persist trained sklearn pipelines (.joblib) and JSON registry metadata."""
    target_dir = out_dir / subdir
    target_dir.mkdir(parents=True, exist_ok=True)

    registry_entries: list[dict[str, Any]] = []
    for (sector, model_name), meta in bundle.items():
        fname = f"{sector}__{model_name}.joblib"
        fpath = target_dir / fname
        joblib.dump(meta["pipeline"], fpath)
        registry_entries.append(
            {
                "file": fname,
                "sector": sector,
                "model_name": model_name,
                "track": meta["track"],
                "target": meta["target"],
                "numeric_features": meta["numeric_features"],
                "categorical_features": meta["categorical_features"],
                "alpha": meta["alpha"],
                "train_period": meta["train_period"],
                "train_rows": meta["train_rows"],
                "train_mae": round(meta["train_mae"], 6),
                "train_rmse": round(meta["train_rmse"], 6),
                "uncalibrated_resid_p10": round(meta["resid_p10"], 6),
                "uncalibrated_resid_p90": round(meta["resid_p90"], 6),
            }
        )

    registry_path = target_dir / "model_registry.json"
    registry_path.write_text(
        json.dumps(
            {
                "saved_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                "model_count": len(registry_entries),
                "models": registry_entries,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return registry_path


def load_saved_pipeline(
    sector: str,
    model_name: str,
    subdir: str = "holdout_2002_2017",
    out_dir: Path = MODELS_DIR,
) -> Pipeline:
    """Reload a persisted sklearn Pipeline from disk."""
    return joblib.load(out_dir / subdir / f"{sector}__{model_name}.joblib")


def get_model_coefficients(bundle_entry: dict[str, Any]) -> pd.DataFrame:
    """Extract standardized Ridge coefficients for transparent model inspection."""
    pipe: Pipeline = bundle_entry["pipeline"]
    pre = pipe.named_steps["preprocessor"]
    reg = pipe.named_steps["regressor"]
    feature_names = list(pre.get_feature_names_out())
    coefs = reg.coef_
    df = pd.DataFrame(
        {
            "Feature": [
                n.replace("numeric__", "").replace("categorical__", "")
                for n in feature_names
            ],
            "Standardized_Coefficient": coefs,
            "Abs_Coefficient": np.abs(coefs),
        }
    ).sort_values("Abs_Coefficient", ascending=False)
    df["Intercept"] = float(reg.intercept_)
    return df.reset_index(drop=True)


def compute_subset_metrics(df: pd.DataFrame) -> dict[str, Any]:
    """Compute MAE, RMSE, Mean Error, and R² (with small-sample guard) on a prediction slice."""
    if df.empty:
        return {
            "n": 0,
            "MAE": None,
            "RMSE": None,
            "Mean_Error": None,
            "R2": None,
            "R2_Note": "No observations available.",
        }
    y_true = df["Actual_Growth"].to_numpy(dtype=float)
    y_pred = df["Predicted_Growth"].to_numpy(dtype=float)
    errs = y_true - y_pred
    n = len(df)
    r2_val = None
    r2_note = "Reliable"
    if n >= 2 and np.var(y_true) > 1e-12:
        r2_val = float(r2_score(y_true, y_pred))
        if n < 10:
            r2_note = f"Small sample (n={n}); interpret R² cautiously."
    else:
        r2_note = "R² undefined (fewer than 2 observations or zero target variance)."
    return {
        "n": int(n),
        "MAE": float(np.mean(np.abs(errs))),
        "RMSE": float(np.sqrt(np.mean(errs**2))),
        "Mean_Error": float(np.mean(errs)),
        "R2": r2_val,
        "R2_Note": r2_note,
    }


def build_2025_observed_input_rows(
    model_panel: pd.DataFrame,
    annual_6_market: pd.DataFrame,
    annual_3_family: pd.DataFrame,
) -> pd.DataFrame:
    """Build authentic lagged input rows for target year 2025 using observed 2024 data.

    Does NOT fabricate any 2025 actual economic outcome. Returns features only,
    strictly sourced from observed 2024 World Bank WDI and CMO energy records.
    """
    e24 = annual_6_market[annual_6_market["Year"] == 2024]
    e23 = annual_6_market[annual_6_market["Year"] == 2023]
    f24 = annual_3_family[annual_3_family["Year"] == 2024]
    econ24 = model_panel[model_panel["Year"] == 2024].copy()

    if e24.empty or f24.empty or econ24.empty:
        return pd.DataFrame()

    e24_row = e24.iloc[0]
    f24_row = f24.iloc[0]
    lag2_shocks = float(e23.iloc[0]["Total_Market_Shocks"]) if not e23.empty else np.nan

    rows: list[dict[str, Any]] = []
    for _, erow in econ24.iterrows():
        rows.append(
            {
                "Country": erow["Country"],
                "Country_Name": erow["Country_Name"],
                "Year": 2025,
                "Input_Data_Year": 2024,
                "Previous_Energy_Dependency": float(erow["Energy_Dependency"]),
                "Previous_Manufacturing_Growth": float(erow["Manufacturing_Growth"]),
                "Previous_Agriculture_Growth": float(erow["Agriculture_Growth"]),
                "Previous_Year_Shocks": float(e24_row["Total_Market_Shocks"]),
                "Previous_Year_Multi_Shocks": float(e24_row["Months_With_2Plus_Shocks"]),
                "Previous_Year_Average_Shocks": float(e24_row["Average_Markets_Shocked"]),
                "Previous_Year_Mean_4Bucket_GSR": float(e24_row["Mean_Family_Balanced_GSR_4Bucket"]),
                "Previous_Year_Energy_Volatility": float(e24_row["Mean_Monthly_Return_Volatility"]),
                "Previous_Year_Shock_Persistence": float(e24_row["Max_Shock_Persistence_Run"]),
                "Previous_Year_Cooccurrence_Rate": float(e24_row["Cross_Market_Cooccurrence_Rate"]),
                "Lag2_Year_Shocks": lag2_shocks,
                "Previous_Oil_Shock_Months": float(f24_row["Oil_Shock_Months"]),
                "Previous_Gas_Shock_Months": float(f24_row["Gas_Shock_Months"]),
                "Previous_Coal_Shock_Months": float(f24_row["Coal_Shock_Months"]),
                "Previous_Multi_Family_Shock_Months": float(f24_row["Months_With_2Plus_Families"]),
                "Previous_All_3_Family_Shock_Months": float(f24_row["Months_With_All_3_Families"]),
                "Estimate_Type": "Observed_2024_Inputs_To_2025_Estimate_No_Actual_Yet",
            }
        )
    return pd.DataFrame(rows).sort_values("Country").reset_index(drop=True)


def predict_2025_observed_estimates(
    full_bundle: dict[tuple[str, str], dict[str, Any]],
    inputs_2025: pd.DataFrame,
) -> pd.DataFrame:
    """Run all trained (2002–2024) pipelines on observed 2024 inputs to estimate 2025."""
    if inputs_2025.empty:
        return pd.DataFrame()

    out_rows: list[dict[str, Any]] = []
    for (sector, model_name), entry in full_bundle.items():
        pipe: Pipeline = entry["pipeline"]
        cols = entry["numeric_features"] + entry["categorical_features"]
        preds = pipe.predict(inputs_2025[cols])
        for i, pred in enumerate(preds):
            out_rows.append(
                {
                    "Country": inputs_2025.iloc[i]["Country"],
                    "Country_Name": inputs_2025.iloc[i]["Country_Name"],
                    "Target_Year": 2025,
                    "Input_Data_Year": 2024,
                    "Sector": sector,
                    "Model": model_name,
                    "Track": entry["track"],
                    "Train_Period": entry["train_period"],
                    "Estimate_Type": "Observed-2024 → 2025 Out-of-Sample Estimate (No Actual Yet)",
                    "Predicted_Growth": float(pred),
                    "Uncalibrated_P10_Bound": float(pred + entry["resid_p10"]),
                    "Uncalibrated_P90_Bound": float(pred + entry["resid_p90"]),
                    "Actual_Growth": np.nan,
                }
            )
    return pd.DataFrame(out_rows)


def predict_custom_scenario(
    bundle_entry: dict[str, Any],
    country_code: str,
    scenario_inputs: dict[str, float],
    target_year_label: int = 2026,
) -> dict[str, Any]:
    """Generate a single transparent scenario-based estimate from explicit user assumptions.

    Requires every numeric feature needed by the selected model to be supplied
    explicitly (or passed via caller defaults clearly displayed in the UI).
    """
    if country_code not in COUNTRIES:
        raise ValueError(f"Unsupported country code: {country_code}. Must be one of {list(COUNTRIES)}.")

    row: dict[str, Any] = {"Country": country_code}
    missing: list[str] = []
    for feat in bundle_entry["numeric_features"]:
        if feat not in scenario_inputs:
            missing.append(feat)
        else:
            row[feat] = float(scenario_inputs[feat])
    if missing:
        raise ValueError(f"Missing required scenario inputs: {missing}")

    X = pd.DataFrame([row])
    cols = bundle_entry["numeric_features"] + bundle_entry["categorical_features"]
    pred = float(bundle_entry["pipeline"].predict(X[cols])[0])
    return {
        "Country": country_code,
        "Country_Name": COUNTRIES[country_code],
        "Sector": bundle_entry["sector"],
        "Model": bundle_entry["model_name"],
        "Track": bundle_entry["track"],
        "Train_Period": bundle_entry["train_period"],
        "Target_Year_Label": target_year_label,
        "Estimate_Type": "Custom Scenario-Based Estimate (User Assumptions — Not Actual Future Data)",
        "Predicted_Growth": pred,
        "Uncalibrated_P10_Bound": pred + bundle_entry["resid_p10"],
        "Uncalibrated_P90_Bound": pred + bundle_entry["resid_p90"],
        "Inputs_Used": {k: row[k] for k in bundle_entry["numeric_features"]},
    }
