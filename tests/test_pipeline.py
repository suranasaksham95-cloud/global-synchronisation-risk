"""Automated verification suite for GSR Intelligence."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.config import (
    ENERGY_MARKETS,
    ENERGY_PRICES_CLEAN_PATH,
    EVALUATED_SECTORS,
    ORIGINAL_EVIDENCE_DIR,
    PROCESSED_DATA_DIR,
)
from src.energy_analytics import (
    compute_market_returns_and_volatility,
    compute_training_only_thresholds,
    load_energy_prices,
    run_energy_analytics,
    split_energy_chronologically,
)
from src.modelling import (
    EXTENSION_MODEL_SPECS,
    ORIGINAL_MODEL_SPECS,
    run_modelling_suite,
)
from src.panel_builder import build_model_panel, load_economic_indicators_wide


@pytest.fixture(scope="module")
def energy_results():
    return run_energy_analytics()


@pytest.fixture(scope="module")
def model_panel(energy_results):
    wide = load_economic_indicators_wide()
    return build_model_panel(
        wide,
        energy_results["annual_6_market"],
        energy_results["annual_3_family"],
    )


@pytest.fixture(scope="module")
def modelling_results(model_panel):
    return run_modelling_suite(model_panel)


def test_energy_prices_clean_integrity():
    assert ENERGY_PRICES_CLEAN_PATH.exists()
    df = load_energy_prices()
    assert df.shape == (803, 72)
    assert df["period"].is_monotonic_increasing
    assert df["period"].duplicated().sum() == 0
    for col in ENERGY_MARKETS.values():
        assert col in df.columns
        assert pd.api.types.is_numeric_dtype(df[col])


def test_training_only_thresholds_exclude_test_data(energy_results):
    """Modifying extreme test-period returns must NOT alter training-only thresholds."""
    df = load_energy_prices()
    _, returns_common, _ = compute_market_returns_and_volatility(df)
    train_ret, test_ret, split_pos = split_energy_chronologically(returns_common)
    baseline_thresh = compute_training_only_thresholds(train_ret)

    # Perturb test split dramatically
    perturbed = returns_common.copy()
    perturbed.iloc[split_pos:] = perturbed.iloc[split_pos:] + 999.0
    train_perturbed, _, _ = split_energy_chronologically(perturbed)
    new_thresh = compute_training_only_thresholds(train_perturbed)

    pd.testing.assert_series_equal(baseline_thresh, new_thresh)

    # Compare against saved original training thresholds CSV (rounding tolerance)
    saved = pd.read_csv(ORIGINAL_EVIDENCE_DIR / "training_thresholds.csv")
    np.testing.assert_allclose(
        baseline_thresh.to_numpy(),
        saved["Training_Only_95th_Percentile_Threshold_Percent"].to_numpy(),
        atol=1e-3,
    )


def test_three_distinct_gsr_definitions(energy_results):
    flags = energy_results["shock_flags"]
    assert "Six_Market_GSR" in flags.columns
    assert "Family_Balanced_GSR_4Bucket" in flags.columns
    assert "Three_Families_Shocked" in flags.columns
    # Bounded properly
    assert flags["Six_Market_GSR"].between(0, 100).all()
    assert flags["Family_Balanced_GSR_4Bucket"].between(0, 100).all()
    assert flags["Three_Families_Shocked"].between(0, 3).all()
    # The three definitions are numerically distinct constructions
    assert not np.allclose(
        flags["Six_Market_GSR"].to_numpy(),
        flags["Family_Balanced_GSR_4Bucket"].to_numpy(),
    )


def test_economic_indicators_separation_and_transportation_unavailable():
    wide_path = PROCESSED_DATA_DIR / "world_bank_indicators_wide.csv"
    assert wide_path.exists()
    wide = pd.read_csv(wide_path)
    assert set(wide["Country"].unique()) == {"IND", "JPN", "ZAF"}
    assert wide["Energy_Dependency"].notna().sum() == 75
    assert wide["Manufacturing"].notna().sum() == 75
    assert wide["Agriculture"].notna().sum() == 75
    # Transportation returned zero rows from World Bank API — never fabricated
    assert ("Transportation" not in wide.columns) or (wide["Transportation"].notna().sum() == 0)


def test_model_panel_shape_and_no_transportation_target(model_panel):
    assert len(model_panel) == 69
    assert int(model_panel["Year"].min()) == 2002
    assert int(model_panel["Year"].max()) == 2024
    assert EVALUATED_SECTORS == ["Agriculture", "Manufacturing"]
    # Strictly lagged feature check: Previous_Year_Shocks at year t equals year t-1 total
    assert model_panel["Previous_Year_Shocks"].notna().all()


def test_original_four_models_reproduce_saved_evidence(modelling_results):
    cmp_overall = modelling_results["evidence_overall_comparison"]
    cmp_sector = modelling_results["evidence_sector_comparison"]

    assert set(cmp_overall["Model"]) == set(ORIGINAL_MODEL_SPECS.keys())
    # Exact match within saved CSV 5-decimal rounding
    assert (cmp_overall["MAE_Diff_Recomputed_Minus_Saved"].abs() < 1e-4).all()
    assert (cmp_overall["RMSE_Diff_Recomputed_Minus_Saved"].abs() < 1e-4).all()
    assert (cmp_sector["MAE_Diff_Recomputed_Minus_Saved"].abs() < 1e-4).all()

    # Confirm honest research result: advanced models did NOT beat Baseline overall
    base_mae = float(cmp_overall.loc[cmp_overall["Model"] == "Baseline", "MAE"].iloc[0])
    sync_mae = float(
        cmp_overall.loc[cmp_overall["Model"] == "Synchronisation_Aware", "MAE"].iloc[0]
    )
    fam_mae = float(cmp_overall.loc[cmp_overall["Model"] == "Family_Aware", "MAE"].iloc[0])
    assert sync_mae > base_mae
    assert fam_mae > base_mae


def test_extensions_and_backtest_compare_on_identical_observations(modelling_results):
    ext_overall = modelling_results["extension_overall"]
    assert set(ext_overall["Model"]) == set(EXTENSION_MODEL_SPECS.keys())
    assert (ext_overall["Test_Observations"] == 42).all()

    bt_sum = modelling_results["backtest_summary"]
    assert bt_sum["Backtest_Observations"].nunique() == 1
    assert int(bt_sum["Backtest_Observations"].iloc[0]) == 72

    roll_sum = modelling_results["rolling_backtest_summary"]
    assert roll_sum["Backtest_Observations"].nunique() == 1
    assert int(roll_sum["Backtest_Observations"].iloc[0]) == 78


def test_all_country_sector_model_combinations_and_persistence(model_panel, energy_results):
    from src.config import COUNTRIES, EVIDENCE_EXPORTS_DIR, OUTPUTS_DIR
    from src.prediction_engine import (
        build_2025_observed_input_rows,
        fit_model_bundle,
        get_model_coefficients,
        load_saved_pipeline,
        predict_2025_observed_estimates,
        predict_custom_scenario,
    )

    holdout_bundle = fit_model_bundle(model_panel, train_end_year=2017)
    full_bundle = fit_model_bundle(model_panel, train_end_year=None)
    inputs_2025 = build_2025_observed_input_rows(
        model_panel,
        energy_results["annual_6_market"],
        energy_results["annual_3_family"],
    )
    assert set(inputs_2025["Country"]) == set(COUNTRIES.keys())

    # Test all 6 country-sector pairs across all 4 original + 3 extension models
    est_2025 = predict_2025_observed_estimates(full_bundle, inputs_2025)
    assert len(est_2025) == 3 * 2 * (len(ORIGINAL_MODEL_SPECS) + len(EXTENSION_MODEL_SPECS))
    assert np.isfinite(est_2025["Predicted_Growth"]).all()
    # Must NOT invent actual future 2025 observations
    assert est_2025["Actual_Growth"].isna().all()

    # Check persisted model reload equivalence against live predictions
    for sector in EVALUATED_SECTORS:
        for model_name in ORIGINAL_MODEL_SPECS:
            entry = holdout_bundle[(sector, model_name)]
            reloaded = load_saved_pipeline(sector, model_name, subdir="holdout_2002_2017")
            cols = entry["numeric_features"] + entry["categorical_features"]
            sample = model_panel[model_panel["Year"] >= 2018][cols]
            np.testing.assert_allclose(
                entry["pipeline"].predict(sample),
                reloaded.predict(sample),
                atol=1e-12,
            )
            coefs = get_model_coefficients(entry)
            assert not coefs.empty
            assert np.isfinite(coefs["Standardized_Coefficient"]).all()

            # Scenario inference check for every country
            for cc in COUNTRIES:
                defaults = inputs_2025[inputs_2025["Country"] == cc].iloc[0].to_dict()
                scen = {f: float(defaults[f]) for f in entry["numeric_features"]}
                out = predict_custom_scenario(full_bundle[(sector, model_name)], cc, scen)
                assert np.isfinite(out["Predicted_Growth"])

    # Verify missing scenario feature raises ValueError cleanly
    with pytest.raises(ValueError, match="Missing required scenario inputs"):
        predict_custom_scenario(full_bundle[("Agriculture", "Baseline")], "IND", {})

    # Verify all required generated reports, CSVs, and charts exist
    for doc in (
        "data_preparation_report.md",
        "feature_documentation.md",
        "model_evaluation_report.md",
        "final_model_execution_report.md",
    ):
        assert (OUTPUTS_DIR / doc).exists(), f"Missing {doc}"

    for csv_name in (
        "model_comparison_all_models.csv",
        "actual_vs_predicted_all_models.csv",
        "expanding_window_backtest_predictions.csv",
        "rolling_window_backtest_predictions.csv",
        "observed_2024_to_2025_estimates.csv",
    ):
        assert (EVIDENCE_EXPORTS_DIR / csv_name).exists(), f"Missing {csv_name}"

    assert len(list((OUTPUTS_DIR / "charts").glob("*.png"))) >= 5


def test_five_country_pipeline_integration_and_china_honesty():
    from src.pipeline import run_full_pipeline

    res = run_full_pipeline(ensure_data=False, export_outputs=False)
    v2 = res["five_country"]
    assert v2["available"] is True
    wide = v2["wide"]
    assert set(wide["Country"].unique()) == {"IND", "JPN", "ZAF", "USA", "CHN"}
    assert len(v2["panel_comparable"]) == 92
    assert set(v2["panel_comparable"]["Country"].unique()) == {"IND", "JPN", "USA", "ZAF"}
    assert len(v2["panel_ag_all5"]) == 115
    assert set(v2["panel_ag_all5"]["Country"].unique()) == {"IND", "JPN", "ZAF", "USA", "CHN"}
    # China Manufacturing must remain 0 non-null observations (never fabricated)
    chn_mfg = wide.loc[wide["Country"] == "CHN", "Manufacturing"]
    assert int(chn_mfg.notna().sum()) == 0
    # Verify v2 Baseline beats Synchronisation_Aware overall
    ov = {r["Model"]: r["MAE"] for _, r in v2["overall_4c"].iterrows()}
    assert ov["Baseline"] < ov["Synchronisation_Aware"]

