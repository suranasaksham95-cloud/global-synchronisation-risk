"""End-to-end orchestrator for GSR Intelligence.

Loads prepared datasets, executes energy analytics, builds the leakage-safe
annual panel, trains and persists Ridge models, runs original reproducibility,
controlled extensions, expanding/rolling backtests, observed-2024 -> 2025
estimates, and exports auditable CSV/JSON/Markdown/PNG evidence artefacts.
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from src.config import (
    ENERGY_PRICES_CLEAN_PATH,
    EVIDENCE_EXPORTS_DIR,
    MODEL_TRAIN_END_YEAR,
    OUTPUTS_DIR,
    PROCESSED_DATA_DIR,
)
from src.data_pipeline import run_data_preparation
from src.energy_analytics import run_energy_analytics
from src.five_country_pipeline import (
    FIVE_COUNTRY_OUT_DIR,
    FIVE_COUNTRY_PROCESSED_DIR,
    build_five_country_panel,
    evaluate_five_country_experiment,
    write_five_country_report,
)
from src.modelling import run_modelling_suite
from src.panel_builder import (
    build_model_panel,
    compute_country_exposure_summary,
    load_economic_indicators_wide,
)
from src.prediction_engine import (
    build_2025_observed_input_rows,
    fit_model_bundle,
    predict_2025_observed_estimates,
    save_model_bundle,
)
from src.report_generator import (
    generate_evaluation_and_execution_reports,
    generate_feature_documentation,
    generate_static_charts,
)


def run_full_pipeline(
    ensure_data: bool = False,
    export_outputs: bool = True,
) -> dict[str, Any]:
    """Execute the full GSR Intelligence analytical & ML prediction pipeline."""
    if ensure_data or not ENERGY_PRICES_CLEAN_PATH.exists() or not (
        PROCESSED_DATA_DIR / "world_bank_indicators_wide.csv"
    ).exists():
        run_data_preparation(force_refresh_indicators=False)

    energy_results = run_energy_analytics()
    indicators_wide = load_economic_indicators_wide()
    model_panel = build_model_panel(
        indicators_wide=indicators_wide,
        annual_6_market=energy_results["annual_6_market"],
        annual_3_family=energy_results["annual_3_family"],
    )
    exposure_summary = compute_country_exposure_summary(model_panel)
    model_results = run_modelling_suite(model_panel)

    # Fit reusable trained model bundles (holdout 2002-2017 & full 2002-2024)
    holdout_bundle = fit_model_bundle(model_panel, train_end_year=MODEL_TRAIN_END_YEAR)
    full_bundle = fit_model_bundle(model_panel, train_end_year=None)

    # Build authentic observed-2024 inputs for target year 2025 (NO actual 2025 invented)
    inputs_2025 = build_2025_observed_input_rows(
        model_panel,
        energy_results["annual_6_market"],
        energy_results["annual_3_family"],
    )
    estimates_2025 = predict_2025_observed_estimates(full_bundle, inputs_2025)

    val_summary_path = OUTPUTS_DIR / "data_validation_summary.json"
    validation_summary = (
        json.loads(val_summary_path.read_text(encoding="utf-8"))
        if val_summary_path.exists()
        else {}
    )

    five_country_bundle = _load_five_country_bundle(
        energy_results["annual_6_market"],
        energy_results["annual_3_family"],
    )

    bundle_out: dict[str, Any] = {
        "energy": energy_results,
        "indicators_wide": indicators_wide,
        "model_panel": model_panel,
        "exposure_summary": exposure_summary,
        "modelling": model_results,
        "holdout_bundle": holdout_bundle,
        "full_bundle": full_bundle,
        "inputs_2025": inputs_2025,
        "estimates_2025": estimates_2025,
        "validation_summary": validation_summary,
        "five_country": five_country_bundle,
    }

    if export_outputs:
        _export_artefacts(bundle_out)

    return bundle_out


def _load_five_country_bundle(
    annual_6_market: pd.DataFrame,
    annual_3_family: pd.DataFrame,
) -> dict[str, Any]:
    """Load and compute verified v2 five-country datasets and evaluations offline."""
    wide_path = FIVE_COUNTRY_PROCESSED_DIR / "five_country_indicators_wide.csv"
    meta_path = FIVE_COUNTRY_PROCESSED_DIR / "five_country_indicator_metadata.csv"
    if not wide_path.exists() or not meta_path.exists():
        return {"available": False}

    wide_df = pd.read_csv(wide_path).sort_values(["Country", "Year"]).reset_index(drop=True)
    wide_df["Agriculture_Growth"] = (
        wide_df.groupby("Country")["Agriculture"].pct_change(fill_method=None) * 100.0
    )
    wide_df["Manufacturing_Growth"] = (
        wide_df.groupby("Country")["Manufacturing"].pct_change(fill_method=None) * 100.0
    )
    meta_df = pd.read_csv(meta_path)

    panel_4c = build_five_country_panel(wide_df, annual_6_market, annual_3_family)
    overall_4c, sector_4c, preds_4c, exp_meta = evaluate_five_country_experiment(panel_4c)

    ag_all5_panel = pd.read_csv(
        FIVE_COUNTRY_PROCESSED_DIR / "five_country_agriculture_all5_panel.csv"
    )
    ag_all5_perf = pd.read_csv(
        FIVE_COUNTRY_OUT_DIR / "five_country_agriculture_all5_performance.csv"
    )
    ag_all5_preds = pd.read_csv(
        FIVE_COUNTRY_OUT_DIR / "five_country_agriculture_all5_predictions.csv"
    )
    summary_table = pd.read_csv(FIVE_COUNTRY_OUT_DIR / "five_country_summary.csv")
    summary_meta_path = FIVE_COUNTRY_OUT_DIR / "five_country_summary_metadata.json"
    summary_meta = (
        json.loads(summary_meta_path.read_text(encoding="utf-8"))
        if summary_meta_path.exists()
        else {}
    )

    return {
        "available": True,
        "wide": wide_df,
        "metadata": meta_df,
        "panel_comparable": panel_4c,
        "panel_ag_all5": ag_all5_panel,
        "overall_4c": overall_4c,
        "sector_4c": sector_4c,
        "preds_4c": preds_4c,
        "ag_all5_perf": ag_all5_perf,
        "ag_all5_preds": ag_all5_preds,
        "summary_table": summary_table,
        "summary_meta": summary_meta,
        "experiment_meta": exp_meta,
    }


def _export_artefacts(results: dict[str, Any]) -> None:
    """Persist processed tables, trained models, charts, CSVs, and Markdown reports."""
    EVIDENCE_EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

    energy = results["energy"]
    model_panel = results["model_panel"]
    exposure_summary = results["exposure_summary"]
    modelling = results["modelling"]

    # Processed analytical datasets
    energy["shock_flags"].to_csv(PROCESSED_DATA_DIR / "monthly_energy_shocks_and_gsr.csv")
    energy["annual_6_market"].to_csv(
        PROCESSED_DATA_DIR / "annual_energy_disruptions_reconstructed.csv", index=False
    )
    energy["annual_3_family"].to_csv(
        PROCESSED_DATA_DIR / "annual_family_synchronisation_reconstructed.csv", index=False
    )
    model_panel.to_csv(
        PROCESSED_DATA_DIR / "gsr_integrated_panel_reconstructed.csv", index=False
    )

    # Exportable CSV evidence tables
    energy["threshold_table"].to_csv(
        EVIDENCE_EXPORTS_DIR / "training_only_thresholds.csv", index=False
    )
    energy["shock_distribution"].to_csv(
        EVIDENCE_EXPORTS_DIR / "six_market_shock_distribution.csv", index=False
    )
    energy["jaccard_matrix"].to_csv(
        EVIDENCE_EXPORTS_DIR / "shock_jaccard_similarity_matrix.csv"
    )
    energy["lead_lag_train"].to_csv(
        EVIDENCE_EXPORTS_DIR / "cross_market_lead_lag_train.csv", index=False
    )
    energy["lead_lag_full"].to_csv(
        EVIDENCE_EXPORTS_DIR / "cross_market_lead_lag_full.csv", index=False
    )
    exposure_summary.to_csv(
        EVIDENCE_EXPORTS_DIR / "country_exposure_summary.csv", index=False
    )
    modelling["evidence_overall_comparison"].to_csv(
        EVIDENCE_EXPORTS_DIR / "original_models_overall_vs_saved_evidence.csv", index=False
    )
    modelling["evidence_sector_comparison"].to_csv(
        EVIDENCE_EXPORTS_DIR / "original_models_sector_vs_saved_evidence.csv", index=False
    )
    modelling["original_paired"].to_csv(
        EVIDENCE_EXPORTS_DIR / "original_models_paired_comparisons.csv", index=False
    )
    modelling["original_predictions"].to_csv(
        EVIDENCE_EXPORTS_DIR / "original_models_row_level_predictions.csv", index=False
    )
    modelling["extension_overall"].to_csv(
        EVIDENCE_EXPORTS_DIR / "extension_models_overall.csv", index=False
    )
    modelling["extension_sector"].to_csv(
        EVIDENCE_EXPORTS_DIR / "extension_models_sector.csv", index=False
    )
    modelling["extension_paired"].to_csv(
        EVIDENCE_EXPORTS_DIR / "extension_models_paired_comparisons.csv", index=False
    )
    modelling["combined_overall"].to_csv(
        EVIDENCE_EXPORTS_DIR / "model_comparison_all_models.csv", index=False
    )
    modelling["combined_predictions"].to_csv(
        EVIDENCE_EXPORTS_DIR / "actual_vs_predicted_all_models.csv", index=False
    )
    modelling["backtest_summary"].to_csv(
        EVIDENCE_EXPORTS_DIR / "expanding_window_backtest_summary.csv", index=False
    )
    modelling["backtest_folds"].to_csv(
        EVIDENCE_EXPORTS_DIR / "expanding_window_backtest_predictions.csv", index=False
    )
    modelling["rolling_backtest_summary"].to_csv(
        EVIDENCE_EXPORTS_DIR / "rolling_window_backtest_summary.csv", index=False
    )
    modelling["rolling_backtest_folds"].to_csv(
        EVIDENCE_EXPORTS_DIR / "rolling_window_backtest_predictions.csv", index=False
    )
    if not results["estimates_2025"].empty:
        results["estimates_2025"].to_csv(
            EVIDENCE_EXPORTS_DIR / "observed_2024_to_2025_estimates.csv", index=False
        )

    # Persist trained scikit-learn Pipelines + JSON registries
    save_model_bundle(results["holdout_bundle"], subdir="holdout_2002_2017")
    save_model_bundle(results["full_bundle"], subdir="full_2002_2024")

    # Generate static publication charts & Markdown reports
    chart_paths = generate_static_charts(results)
    generate_feature_documentation()
    generate_evaluation_and_execution_reports(results, chart_paths)


if __name__ == "__main__":
    results = run_full_pipeline(ensure_data=False, export_outputs=True)
    print("=== ORIGINAL REPRODUCIBILITY TRACK VS SAVED EVIDENCE ===")
    print(
        results["modelling"]["evidence_overall_comparison"][
            ["Model", "MAE", "Saved_Evidence_MAE", "MAE_Diff_Recomputed_Minus_Saved", "RMSE", "Saved_Evidence_RMSE"]
        ].to_string(index=False)
    )
    print("\n=== ROLLING 10-YEAR BACKTEST (2012-2024) ===")
    print(results["modelling"]["rolling_backtest_summary"].to_string(index=False))
    print("\n=== OBSERVED-2024 -> 2025 ESTIMATES (NO ACTUAL YET, BASELINE) ===")
    est25 = results["estimates_2025"]
    if not est25.empty:
        print(
            est25[est25["Model"] == "Baseline"][
                ["Country", "Sector", "Predicted_Growth", "Uncalibrated_P10_Bound", "Uncalibrated_P90_Bound"]
            ].round(3).to_string(index=False)
        )
    print(f"\nExported complete evidence bundle to: {OUTPUTS_DIR}")
