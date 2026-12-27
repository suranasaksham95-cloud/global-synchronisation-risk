"""Leakage-safe economic panel builder for GSR Intelligence.

Joins authentic World Bank country-year indicators (IND, JPN, ZAF; 2000–2024)
with lagged annual energy disruption features. Strictly enforces that all
predictors use information from year (t - 1) or earlier when predicting year t.
"""

from __future__ import annotations

import pandas as pd

from src.config import COUNTRIES, PROCESSED_DATA_DIR


def load_economic_indicators_wide(
    path=PROCESSED_DATA_DIR / "world_bank_indicators_wide.csv",
) -> pd.DataFrame:
    """Load wide World Bank economic indicators table (preserving raw NaNs)."""
    return pd.read_csv(path).sort_values(["Country", "Year"]).reset_index(drop=True)


def build_model_panel(
    indicators_wide: pd.DataFrame,
    annual_6_market: pd.DataFrame,
    annual_3_family: pd.DataFrame,
) -> pd.DataFrame:
    """Construct the integrated leakage-safe annual country-sector modelling panel.

    Original notebook panel covers 2002–2024 across IND, JPN, ZAF (69 rows).
    Every predictor column prefixed with `Previous_` comes strictly from (Year - 1).
    """
    econ = indicators_wide[indicators_wide["Country"].isin(COUNTRIES.keys())].copy()
    econ = econ.sort_values(["Country", "Year"]).reset_index(drop=True)

    # Annual sector real value-added growth (%)
    econ["Manufacturing_Growth"] = (
        econ.groupby("Country")["Manufacturing"].pct_change(fill_method=None) * 100.0
    )
    econ["Agriculture_Growth"] = (
        econ.groupby("Country")["Agriculture"].pct_change(fill_method=None) * 100.0
    )

    # Strictly lagged country features (t - 1)
    for col in ("Energy_Dependency", "Manufacturing_Growth", "Agriculture_Growth"):
        econ[f"Previous_{col}"] = econ.groupby("Country")[col].shift(1)

    # Prepare strictly lagged (t -> t+1) 6-market annual energy features
    e6 = annual_6_market.sort_values("Year").copy()
    e6["Year"] = e6["Year"] + 1
    e6 = e6.rename(
        columns={
            "Total_Market_Shocks": "Previous_Year_Shocks",
            "Months_With_2Plus_Shocks": "Previous_Year_Multi_Shocks",
            "Average_Markets_Shocked": "Previous_Year_Average_Shocks",
            "Months_With_Any_Shock": "Previous_Year_Any_Shock_Months",
            "Maximum_Markets_Shocked": "Previous_Year_Max_Markets_Shocked",
            "Mean_Six_Market_GSR": "Previous_Year_Mean_Six_Market_GSR",
            "Mean_Family_Balanced_GSR_4Bucket": "Previous_Year_Mean_4Bucket_GSR",
            # Controlled extension features (strictly lagged)
            "Mean_Monthly_Return_Volatility": "Previous_Year_Energy_Volatility",
            "Max_Shock_Persistence_Run": "Previous_Year_Shock_Persistence",
            "Cross_Market_Cooccurrence_Rate": "Previous_Year_Cooccurrence_Rate",
        }
    )

    # Add 2-year lagged disruption feature (t - 2) for persistence extension testing
    e6["Lag2_Year_Shocks"] = e6["Previous_Year_Shocks"].shift(1)

    e6_keep = [
        "Year",
        "Previous_Year_Shocks",
        "Previous_Year_Multi_Shocks",
        "Previous_Year_Average_Shocks",
        "Previous_Year_Any_Shock_Months",
        "Previous_Year_Max_Markets_Shocked",
        "Previous_Year_Mean_Six_Market_GSR",
        "Previous_Year_Mean_4Bucket_GSR",
        "Previous_Year_Energy_Volatility",
        "Previous_Year_Shock_Persistence",
        "Previous_Year_Cooccurrence_Rate",
        "Lag2_Year_Shocks",
    ]

    # Prepare strictly lagged (t -> t+1) 3-family annual energy features (Step 81)
    f3 = annual_3_family.sort_values("Year").copy()
    f3["Year"] = f3["Year"] + 1
    f3 = f3.rename(
        columns={
            "Oil_Shock_Months": "Previous_Oil_Shock_Months",
            "Gas_Shock_Months": "Previous_Gas_Shock_Months",
            "Coal_Shock_Months": "Previous_Coal_Shock_Months",
            "Months_With_Any_Family_Shock": "Previous_Any_Family_Shock_Months",
            "Months_With_2Plus_Families": "Previous_Multi_Family_Shock_Months",
            "Months_With_All_3_Families": "Previous_All_3_Family_Shock_Months",
            "Maximum_Families_Shocked": "Previous_Maximum_Families_Shocked",
        }
    )

    panel = econ.merge(e6[e6_keep], on="Year", how="left").merge(f3, on="Year", how="left")
    panel = panel.sort_values(["Country", "Year"]).reset_index(drop=True)

    # Two-sided country exposure metrics (Steps 71–72; strictly built from Previous_*)
    panel["Previous_Importer_Dependency"] = panel["Previous_Energy_Dependency"].clip(lower=0)
    panel["Previous_Exporter_Dependency"] = -panel["Previous_Energy_Dependency"].clip(upper=0)
    panel["Previous_Import_Side_Exposure"] = (
        panel["Previous_Importer_Dependency"] * panel["Previous_Year_Shocks"]
    )
    panel["Previous_Export_Side_Exposure"] = (
        panel["Previous_Exporter_Dependency"] * panel["Previous_Year_Shocks"]
    )

    # Restrict to complete lagged observations matching the original research panel
    required_cols = [
        "Manufacturing_Growth",
        "Agriculture_Growth",
        "Previous_Manufacturing_Growth",
        "Previous_Agriculture_Growth",
        "Energy_Dependency",
        "Previous_Energy_Dependency",
        "Previous_Year_Shocks",
        "Previous_Year_Multi_Shocks",
        "Previous_Year_Average_Shocks",
        "Previous_Oil_Shock_Months",
        "Previous_Gas_Shock_Months",
        "Previous_Coal_Shock_Months",
        "Previous_Multi_Family_Shock_Months",
        "Previous_All_3_Family_Shock_Months",
    ]
    model_panel = panel.dropna(subset=required_cols).copy().reset_index(drop=True)
    return model_panel


def compute_country_exposure_summary(model_panel: pd.DataFrame) -> pd.DataFrame:
    """Summarise net importer vs net exporter exposure profiles per country."""
    summary = (
        model_panel.groupby(["Country", "Country_Name"])
        .agg(
            Observations=("Year", "count"),
            Year_Min=("Year", "min"),
            Year_Max=("Year", "max"),
            Avg_Net_Energy_Imports_Pct=("Previous_Energy_Dependency", "mean"),
            Avg_Global_Shocks=("Previous_Year_Shocks", "mean"),
            Avg_Import_Side_Exposure=("Previous_Import_Side_Exposure", "mean"),
            Avg_Export_Side_Exposure=("Previous_Export_Side_Exposure", "mean"),
            Avg_Manufacturing_Growth=("Manufacturing_Growth", "mean"),
            Avg_Agriculture_Growth=("Agriculture_Growth", "mean"),
            Std_Manufacturing_Growth=("Manufacturing_Growth", "std"),
            Std_Agriculture_Growth=("Agriculture_Growth", "std"),
        )
        .reset_index()
    )
    summary["Energy_Trade_Position"] = summary["Avg_Net_Energy_Imports_Pct"].apply(
        lambda v: "Net Energy Importer" if v >= 0 else "Net Energy Exporter"
    )
    return summary
