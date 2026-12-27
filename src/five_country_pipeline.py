"""Five-country (IND, JPN, ZAF, CHN, USA) World Bank data acquisition, validation,
and separate experimental evaluation pipeline for GSR v2.

STRICT PRESERVATION RULE:
- Never modifies or overwrites the original 3-country (IND, JPN, ZAF) experiment
  or its processed datasets / saved evidence.
- Raw API responses are saved under GSR_Data/raw/five_country_indicators/.
- Processed datasets are saved under GSR_Data/processed/five_country/.
- Never fabricates missing observations.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from src.config import (
    ENERGY_PRICES_CLEAN_PATH,
    EVALUATED_SECTORS,
    MODEL_TEST_START_YEAR,
    MODEL_TRAIN_END_YEAR,
    OUTPUTS_DIR,
    PROCESSED_DATA_DIR,
    RAW_DATA_DIR,
    WORLD_BANK_API_BASE,
)
from src.energy_analytics import run_energy_analytics
from src.modelling import ORIGINAL_MODEL_SPECS, build_ridge_pipeline

FIVE_COUNTRIES: dict[str, str] = {
    "IND": "India",
    "JPN": "Japan",
    "ZAF": "South Africa",
    "CHN": "China",
    "USA": "United States",
}

FIVE_COUNTRY_RAW_DIR = RAW_DATA_DIR / "five_country_indicators"
FIVE_COUNTRY_PROCESSED_DIR = PROCESSED_DATA_DIR / "five_country"
FIVE_COUNTRY_OUT_DIR = OUTPUTS_DIR / "five_country"

FIVE_COUNTRY_INDICATORS: dict[str, dict[str, str]] = {
    "Energy_Dependency": {
        "code": "EG.IMP.CONS.ZS",
        "name": "Energy imports, net (% of energy use)",
        "unit": "% of energy use (negative = net exporter)",
        "role": "Core exposure predictor (required)",
    },
    "Manufacturing": {
        "code": "NV.IND.MANF.KN",
        "name": "Manufacturing, value added (constant LCU)",
        "unit": "Constant LCU (converted to YoY % growth)",
        "role": "Core sector target (required)",
    },
    "Agriculture": {
        "code": "NV.AGR.TOTL.KN",
        "name": "Agriculture, forestry, and fishing, value added (constant LCU)",
        "unit": "Constant LCU (converted to YoY % growth)",
        "role": "Core sector target (required)",
    },
    "GDP_Growth": {
        "code": "NY.GDP.MKTP.KD.ZG",
        "name": "GDP growth (annual %)",
        "unit": "Annual %",
        "role": "Macroeconomic context indicator",
    },
    "CPI_Inflation": {
        "code": "FP.CPI.TOTL.ZG",
        "name": "Inflation, consumer prices (annual %)",
        "unit": "Annual %",
        "role": "Macroeconomic context indicator",
    },
    "Energy_Use_Per_Capita": {
        "code": "EG.USE.PCAP.KG.OE",
        "name": "Energy use (kg of oil equivalent per capita)",
        "unit": "kg oil equivalent per capita",
        "role": "Supplementary exposure context indicator",
    },
    "Transportation": {
        "code": "NV.SRV.TRAN.KN",
        "name": "Transportation, storage and communication, value added (constant LCU)",
        "unit": "Constant LCU",
        "role": "Availability check only (NOT validated in original models)",
    },
}


def _ensure_dirs() -> None:
    for d in (FIVE_COUNTRY_RAW_DIR, FIVE_COUNTRY_PROCESSED_DIR, FIVE_COUNTRY_OUT_DIR):
        d.mkdir(parents=True, exist_ok=True)


def fetch_five_country_indicators(
    start_year: int = 2000,
    end_year: int = 2024,
    force_refresh: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Fetch authentic World Bank WDI indicators for IND, JPN, ZAF, CHN, USA."""
    _ensure_dirs()
    country_codes = list(FIVE_COUNTRIES.keys())
    country_param = ";".join(country_codes)
    date_param = f"{start_year}:{end_year}"

    all_rows: list[dict[str, Any]] = []
    meta_rows: list[dict[str, Any]] = []
    coverage_report: dict[str, Any] = {}

    for key, spec in FIVE_COUNTRY_INDICATORS.items():
        code = spec["code"]
        raw_path = FIVE_COUNTRY_RAW_DIR / f"{code}_5country.json"
        meta_path = FIVE_COUNTRY_RAW_DIR / f"{code}_metadata.json"

        # Official indicator metadata
        if meta_path.exists() and not force_refresh:
            meta_payload = json.loads(meta_path.read_text(encoding="utf-8"))
        else:
            try:
                r = requests.get(
                    f"{WORLD_BANK_API_BASE}/indicator/{code}",
                    params={"format": "json"},
                    timeout=60,
                )
                r.raise_for_status()
                meta_payload = r.json()
                meta_path.write_text(json.dumps(meta_payload, indent=2), encoding="utf-8")
            except Exception as exc:
                meta_payload = {"error": str(exc)}

        official_name = spec["name"]
        official_note = ""
        official_source = "World Bank World Development Indicators (WDI)"
        if isinstance(meta_payload, list) and len(meta_payload) >= 2 and meta_payload[1]:
            m0 = meta_payload[1][0]
            official_name = m0.get("name") or official_name
            official_note = m0.get("sourceNote") or ""
            src_obj = m0.get("source") or {}
            if isinstance(src_obj, dict) and src_obj.get("value"):
                official_source = f"World Bank WDI — {src_obj['value']}"

        # Country-year data
        source_url = (
            f"{WORLD_BANK_API_BASE}/country/{country_param}/indicator/{code}"
            f"?date={date_param}&format=json&per_page=2000"
        )
        error_msg = None
        if raw_path.exists() and not force_refresh:
            payload = json.loads(raw_path.read_text(encoding="utf-8"))
        else:
            try:
                r = requests.get(
                    f"{WORLD_BANK_API_BASE}/country/{country_param}/indicator/{code}",
                    params={"date": date_param, "format": "json", "per_page": 2000},
                    timeout=60,
                )
                r.raise_for_status()
                payload = r.json()
                raw_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            except Exception as exc:
                payload = None
                error_msg = str(exc)

        per_country: dict[str, dict[str, Any]] = {}
        valid_total = 0
        years_all: list[int] = []
        if isinstance(payload, list) and len(payload) >= 2 and isinstance(payload[1], list):
            for rec in payload[1]:
                iso3 = rec.get("countryiso3code") or ""
                if iso3 not in country_codes:
                    continue
                yr_s = rec.get("date")
                if not yr_s or not str(yr_s).isdigit():
                    continue
                yr = int(yr_s)
                val = rec.get("value")
                all_rows.append(
                    {
                        "Country": iso3,
                        "Country_Name": FIVE_COUNTRIES[iso3],
                        "Year": yr,
                        "Indicator_Key": key,
                        "Indicator_Code": code,
                        "Value": float(val) if val is not None else np.nan,
                    }
                )
                if val is not None:
                    valid_total += 1
                    years_all.append(yr)

            for iso3 in country_codes:
                sub = [
                    r for r in all_rows
                    if r["Indicator_Key"] == key and r["Country"] == iso3
                ]
                vy = sorted(r["Year"] for r in sub if pd.notna(r["Value"]))
                my = sorted(r["Year"] for r in sub if pd.isna(r["Value"]))
                per_country[iso3] = {
                    "non_null_years": len(vy),
                    "missing_years": len(my),
                    "year_min": min(vy) if vy else None,
                    "year_max": max(vy) if vy else None,
                    "missing_year_list": my,
                }
        else:
            for iso3 in country_codes:
                per_country[iso3] = {
                    "non_null_years": 0,
                    "missing_years": end_year - start_year + 1,
                    "year_min": None,
                    "year_max": None,
                    "missing_year_list": list(range(start_year, end_year + 1)),
                }

        status = "available" if valid_total > 0 else "unavailable"
        coverage_report[key] = {
            "code": code,
            "status": status,
            "source_url": source_url,
            "non_null_observations": valid_total,
            "expected_observations": len(country_codes) * (end_year - start_year + 1),
            "year_min": min(years_all) if years_all else None,
            "year_max": max(years_all) if years_all else None,
            "per_country": per_country,
            "error": error_msg,
        }
        meta_rows.append(
            {
                "Indicator_Key": key,
                "Indicator_Code": code,
                "Official_Name": official_name,
                "Definition": official_note,
                "Source": official_source,
                "Source_URL": source_url,
                "Unit": spec["unit"],
                "Frequency": "Annual",
                "Role": spec["role"],
                "Status": status,
                "Non_Null_Obs": valid_total,
                "Expected_Obs": len(country_codes) * (end_year - start_year + 1),
                "Observed_Years": (
                    f"{min(years_all)}–{max(years_all)}" if years_all else "None"
                ),
            }
        )

    long_df = (
        pd.DataFrame(all_rows)
        .sort_values(["Indicator_Key", "Country", "Year"])
        .reset_index(drop=True)
    )
    wide_df = (
        long_df.pivot_table(
            index=["Country", "Country_Name", "Year"],
            columns="Indicator_Key",
            values="Value",
            aggfunc="first",
        )
        .reset_index()
        .sort_values(["Country", "Year"])
        .reset_index(drop=True)
    )
    wide_df.columns.name = None
    meta_df = pd.DataFrame(meta_rows)

    long_df.to_csv(FIVE_COUNTRY_PROCESSED_DIR / "five_country_indicators_long.csv", index=False)
    wide_df.to_csv(FIVE_COUNTRY_PROCESSED_DIR / "five_country_indicators_wide.csv", index=False)
    meta_df.to_csv(FIVE_COUNTRY_PROCESSED_DIR / "five_country_indicator_metadata.csv", index=False)
    return long_df, wide_df, meta_df, coverage_report


def build_five_country_panel(
    wide_df: pd.DataFrame,
    annual_6_market: pd.DataFrame,
    annual_3_family: pd.DataFrame,
) -> pd.DataFrame:
    """Build leakage-safe annual 5-country panel (strictly lagged t-1 features)."""
    econ = wide_df[wide_df["Country"].isin(FIVE_COUNTRIES.keys())].copy()
    econ = econ.sort_values(["Country", "Year"]).reset_index(drop=True)

    econ["Manufacturing_Growth"] = (
        econ.groupby("Country")["Manufacturing"].pct_change(fill_method=None) * 100.0
    )
    econ["Agriculture_Growth"] = (
        econ.groupby("Country")["Agriculture"].pct_change(fill_method=None) * 100.0
    )
    for col in ("Energy_Dependency", "Manufacturing_Growth", "Agriculture_Growth"):
        econ[f"Previous_{col}"] = econ.groupby("Country")[col].shift(1)

    e6 = annual_6_market.sort_values("Year").copy()
    e6["Year"] = e6["Year"] + 1
    e6 = e6.rename(
        columns={
            "Total_Market_Shocks": "Previous_Year_Shocks",
            "Months_With_2Plus_Shocks": "Previous_Year_Multi_Shocks",
            "Average_Markets_Shocked": "Previous_Year_Average_Shocks",
            "Mean_Six_Market_GSR": "Previous_Year_Mean_Six_Market_GSR",
            "Mean_Family_Balanced_GSR_4Bucket": "Previous_Year_Mean_4Bucket_GSR",
        }
    )
    f3 = annual_3_family.sort_values("Year").copy()
    f3["Year"] = f3["Year"] + 1
    f3 = f3.rename(
        columns={
            "Oil_Shock_Months": "Previous_Oil_Shock_Months",
            "Gas_Shock_Months": "Previous_Gas_Shock_Months",
            "Coal_Shock_Months": "Previous_Coal_Shock_Months",
            "Months_With_2Plus_Families": "Previous_Multi_Family_Shock_Months",
            "Months_With_All_3_Families": "Previous_All_3_Family_Shock_Months",
        }
    )

    panel = (
        econ.merge(
            e6[
                [
                    "Year",
                    "Previous_Year_Shocks",
                    "Previous_Year_Multi_Shocks",
                    "Previous_Year_Average_Shocks",
                    "Previous_Year_Mean_Six_Market_GSR",
                    "Previous_Year_Mean_4Bucket_GSR",
                ]
            ],
            on="Year",
            how="left",
        )
        .merge(
            f3[
                [
                    "Year",
                    "Previous_Oil_Shock_Months",
                    "Previous_Gas_Shock_Months",
                    "Previous_Coal_Shock_Months",
                    "Previous_Multi_Family_Shock_Months",
                    "Previous_All_3_Family_Shock_Months",
                ]
            ],
            on="Year",
            how="left",
        )
        .sort_values(["Country", "Year"])
        .reset_index(drop=True)
    )

    panel["Previous_Importer_Dependency"] = panel["Previous_Energy_Dependency"].clip(lower=0)
    panel["Previous_Exporter_Dependency"] = -panel["Previous_Energy_Dependency"].clip(upper=0)
    panel["Previous_Import_Side_Exposure"] = (
        panel["Previous_Importer_Dependency"] * panel["Previous_Year_Shocks"]
    )
    panel["Previous_Export_Side_Exposure"] = (
        panel["Previous_Exporter_Dependency"] * panel["Previous_Year_Shocks"]
    )

    required = [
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
    model_panel = panel.dropna(subset=required).copy().reset_index(drop=True)
    model_panel.to_csv(FIVE_COUNTRY_PROCESSED_DIR / "five_country_model_panel.csv", index=False)
    panel.to_csv(FIVE_COUNTRY_PROCESSED_DIR / "five_country_full_panel_with_gaps.csv", index=False)

    # Sector-specific Agriculture-only panel covering ALL 5 countries (incl. CHN)
    ag_required = [c for c in required if "Manufacturing" not in c]
    ag_all5_panel = panel.dropna(subset=ag_required).copy().reset_index(drop=True)
    ag_all5_panel.to_csv(FIVE_COUNTRY_PROCESSED_DIR / "five_country_agriculture_all5_panel.csv", index=False)
    return model_panel


def evaluate_five_country_experiment(
    model_panel: pd.DataFrame,
    train_end_year: int = MODEL_TRAIN_END_YEAR,
    test_start_year: int = MODEL_TEST_START_YEAR,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Run separate v2 5-country experiment using the exact 4 original Ridge specs."""
    train = model_panel[model_panel["Year"] <= train_end_year].copy()
    test = model_panel[model_panel["Year"] >= test_start_year].copy()

    eligible_test_countries = sorted(test["Country"].unique().tolist())
    sector_rows: list[dict[str, Any]] = []
    pred_rows: list[dict[str, Any]] = []

    for sector in EVALUATED_SECTORS:
        target = f"{sector}_Growth"
        for model_name, raw_feats in ORIGINAL_MODEL_SPECS.items():
            num_feats = [f.replace("{sector}", sector) for f in raw_feats]
            cols = num_feats + ["Country"]
            pipe = build_ridge_pipeline(num_feats, ["Country"], alpha=1.0)
            pipe.fit(train[cols], train[target])
            preds = pipe.predict(test[cols])
            y_test = test[target].to_numpy()
            errs = y_test - preds

            sector_rows.append(
                {
                    "Version": "v2_Five_Country_Expansion",
                    "Sector": sector,
                    "Model": model_name,
                    "Countries_Evaluated": ", ".join(eligible_test_countries),
                    "Train_Observations": len(train),
                    "Test_Observations": len(test),
                    "MAE": float(mean_absolute_error(y_test, preds)),
                    "RMSE": float(np.sqrt(mean_squared_error(y_test, preds))),
                    "R2": float(r2_score(y_test, preds)),
                    "Mean_Error": float(np.mean(errs)),
                }
            )
            for i in range(len(test)):
                pred_rows.append(
                    {
                        "Version": "v2_Five_Country_Expansion",
                        "Country": test.iloc[i]["Country"],
                        "Country_Name": test.iloc[i]["Country_Name"],
                        "Year": int(test.iloc[i]["Year"]),
                        "Sector": sector,
                        "Model": model_name,
                        "Actual_Growth": float(y_test[i]),
                        "Predicted_Growth": float(preds[i]),
                        "Error": float(errs[i]),
                        "Absolute_Error": float(abs(errs[i])),
                    }
                )

    sector_df = pd.DataFrame(sector_rows)
    preds_df = pd.DataFrame(pred_rows)

    overall_rows = []
    for model_name in ORIGINAL_MODEL_SPECS:
        sub = preds_df[preds_df["Model"] == model_name]
        errs = sub["Error"].to_numpy()
        overall_rows.append(
            {
                "Version": "v2_Five_Country_Expansion",
                "Model": model_name,
                "Countries_Evaluated": ", ".join(eligible_test_countries),
                "Test_Observations": len(sub),
                "MAE": float(np.mean(np.abs(errs))),
                "RMSE": float(np.sqrt(np.mean(errs**2))),
                "Mean_Error": float(np.mean(errs)),
                "R2": float(r2_score(sub["Actual_Growth"], sub["Predicted_Growth"])),
            }
        )
    overall_df = pd.DataFrame(overall_rows)

    # Save versioned 5-country experiment outputs separately
    overall_df.to_csv(FIVE_COUNTRY_OUT_DIR / "five_country_overall_performance.csv", index=False)
    sector_df.to_csv(FIVE_COUNTRY_OUT_DIR / "five_country_sector_performance.csv", index=False)
    preds_df.to_csv(FIVE_COUNTRY_OUT_DIR / "five_country_predictions.csv", index=False)

    # Separate Agriculture-only evaluation across ALL 5 countries (IND, JPN, ZAF, CHN, USA)
    ag_panel_path = FIVE_COUNTRY_PROCESSED_DIR / "five_country_agriculture_all5_panel.csv"
    ag_all5_metrics: list[dict[str, Any]] = []
    ag_all5_preds: list[dict[str, Any]] = []
    if ag_panel_path.exists():
        ag_df = pd.read_csv(ag_panel_path)
        ag_train = ag_df[ag_df["Year"] <= train_end_year].copy()
        ag_test = ag_df[ag_df["Year"] >= test_start_year].copy()
        ag_countries = sorted(ag_test["Country"].unique().tolist())
        for model_name, raw_feats in ORIGINAL_MODEL_SPECS.items():
            num_feats = [f.replace("{sector}", "Agriculture") for f in raw_feats]
            cols = num_feats + ["Country"]
            pipe = build_ridge_pipeline(num_feats, ["Country"], alpha=1.0)
            pipe.fit(ag_train[cols], ag_train["Agriculture_Growth"])
            preds = pipe.predict(ag_test[cols])
            y_t = ag_test["Agriculture_Growth"].to_numpy()
            errs = y_t - preds
            ag_all5_metrics.append(
                {
                    "Version": "v2_Five_Country_Agriculture_All5",
                    "Sector": "Agriculture",
                    "Model": model_name,
                    "Countries_Evaluated": ", ".join(ag_countries),
                    "Train_Observations": len(ag_train),
                    "Test_Observations": len(ag_test),
                    "MAE": float(mean_absolute_error(y_t, preds)),
                    "RMSE": float(np.sqrt(mean_squared_error(y_t, preds))),
                    "R2": float(r2_score(y_t, preds)),
                    "Mean_Error": float(np.mean(errs)),
                }
            )
            for i in range(len(ag_test)):
                ag_all5_preds.append(
                    {
                        "Version": "v2_Five_Country_Agriculture_All5",
                        "Country": ag_test.iloc[i]["Country"],
                        "Country_Name": ag_test.iloc[i]["Country_Name"],
                        "Year": int(ag_test.iloc[i]["Year"]),
                        "Sector": "Agriculture",
                        "Model": model_name,
                        "Actual_Growth": float(y_t[i]),
                        "Predicted_Growth": float(preds[i]),
                        "Error": float(errs[i]),
                        "Absolute_Error": float(abs(errs[i])),
                    }
                )
    pd.DataFrame(ag_all5_metrics).to_csv(
        FIVE_COUNTRY_OUT_DIR / "five_country_agriculture_all5_performance.csv", index=False
    )
    pd.DataFrame(ag_all5_preds).to_csv(
        FIVE_COUNTRY_OUT_DIR / "five_country_agriculture_all5_predictions.csv", index=False
    )

    # Country summary table
    csum = (
        model_panel.groupby(["Country", "Country_Name"])
        .agg(
            Panel_Rows=("Year", "count"),
            Year_Min=("Year", "min"),
            Year_Max=("Year", "max"),
            Avg_Energy_Dependency_Pct=("Previous_Energy_Dependency", "mean"),
            Avg_Manufacturing_Growth=("Manufacturing_Growth", "mean"),
            Avg_Agriculture_Growth=("Agriculture_Growth", "mean"),
        )
        .reset_index()
    )
    csum["Energy_Trade_Position"] = csum["Avg_Energy_Dependency_Pct"].apply(
        lambda v: "Net Energy Importer" if v >= 0 else "Net Energy Exporter"
    )
    csum.to_csv(FIVE_COUNTRY_OUT_DIR / "five_country_summary.csv", index=False)

    meta = {
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "total_panel_rows": int(len(model_panel)),
        "countries_in_panel": sorted(model_panel["Country"].unique().tolist()),
        "countries_in_test": eligible_test_countries,
        "year_min": int(model_panel["Year"].min()) if not model_panel.empty else None,
        "year_max": int(model_panel["Year"].max()) if not model_panel.empty else None,
        "rows_by_country": model_panel.groupby("Country").size().to_dict(),
    }
    return overall_df, sector_df, preds_df, meta


def write_five_country_report(
    meta_df: pd.DataFrame,
    coverage: dict[str, Any],
    overall_df: pd.DataFrame,
    exp_meta: dict[str, Any],
) -> Path:
    """Write five_country_data_quality_report.md."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    all_5_present = set(exp_meta["countries_in_panel"]) == set(FIVE_COUNTRIES.keys())
    lines = [
        "# GSR v2 — Five-Country Data Quality & Expansion Report",
        "",
        f"**Generated:** {ts}",
        f"**Countries Requested:** {', '.join(f'{k} ({v})' for k, v in FIVE_COUNTRIES.items())}",
        f"**Original 3-Country Experiment Preserved:** YES (separate version under `GSR_Data/processed/` and `outputs/evidence_exports/`)",
        f"**Five-Country Panel Status:** {'COMPLETE (all 5 countries validated in panel)' if all_5_present else 'PARTIAL — see coverage below'}",
        f"**Model-Ready Panel Rows:** {exp_meta['total_panel_rows']} ({exp_meta['year_min']}–{exp_meta['year_max']})",
        f"**Rows by Country:** `{exp_meta['rows_by_country']}`",
        "",
        "## 1. World Bank Indicator Coverage (2000–2024)",
        "",
        "| Indicator | Code | Status | Non-Null Obs | Observed Years | Role |",
        "|---|---|---|---:|---|---|",
    ]
    for _, r in meta_df.iterrows():
        lines.append(
            f"| {r['Indicator_Key']} | `{r['Indicator_Code']}` | **{r['Status']}** | "
            f"{int(r['Non_Null_Obs'])}/{int(r['Expected_Obs'])} | {r['Observed_Years']} | {r['Role']} |"
        )

    lines.extend(["", "## 2. Core Indicator Coverage by Country", ""])
    for key in ("Energy_Dependency", "Manufacturing", "Agriculture", "GDP_Growth", "CPI_Inflation", "Transportation"):
        info = coverage[key]
        lines.append(f"### {key} (`{info['code']}`)")
        for iso3, cinfo in info["per_country"].items():
            yr = f"{cinfo['year_min']}–{cinfo['year_max']}" if cinfo["year_min"] else "no data"
            miss = f"missing: {cinfo['missing_year_list']}" if cinfo["missing_year_list"] else "complete"
            lines.append(f"- **{iso3} ({FIVE_COUNTRIES[iso3]}):** {cinfo['non_null_years']} yrs ({yr}) — {miss}")
        lines.append("")

    lines.extend(
        [
            "## 3. Separate v2 Five-Country Holdout Results (2018–2024)",
            "",
            "| Model | Countries Evaluated | Test Records | MAE | RMSE | Mean Error | R² |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for _, r in overall_df.iterrows():
        lines.append(
            f"| `{r['Model']}` | {r['Countries_Evaluated']} | {int(r['Test_Observations'])} | "
            f"{r['MAE']:.5f} | {r['RMSE']:.5f} | {r['Mean_Error']:.5f} | {r['R2']:.4f} |"
        )

    lines.extend(
        [
            "",
            "## 4. Source URLs",
            "",
        ]
    )
    for _, r in meta_df.iterrows():
        lines.append(f"- **{r['Indicator_Key']} (`{r['Indicator_Code']}`):** {r['Source_URL']}")

    lines.append("")
    out_path = FIVE_COUNTRY_OUT_DIR / "five_country_data_quality_report.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    (FIVE_COUNTRY_OUT_DIR / "five_country_summary_metadata.json").write_text(
        json.dumps({"generated_at_utc": ts, "coverage": coverage, "experiment": exp_meta}, indent=2),
        encoding="utf-8",
    )
    return out_path


def run_five_country_pipeline(force_refresh: bool = False) -> dict[str, Any]:
    """Run complete authentic 5-country download, validation, and separate v2 evaluation."""
    if not ENERGY_PRICES_CLEAN_PATH.exists():
        raise FileNotFoundError(f"Missing {ENERGY_PRICES_CLEAN_PATH}")
    energy_results = run_energy_analytics()
    long_df, wide_df, meta_df, coverage = fetch_five_country_indicators(
        force_refresh=force_refresh
    )
    model_panel = build_five_country_panel(
        wide_df,
        energy_results["annual_6_market"],
        energy_results["annual_3_family"],
    )
    overall_df, sector_df, preds_df, exp_meta = evaluate_five_country_experiment(model_panel)
    report_path = write_five_country_report(meta_df, coverage, overall_df, exp_meta)
    return {
        "report_path": str(report_path),
        "experiment_meta": exp_meta,
        "overall_performance": overall_df.to_dict(orient="records"),
        "coverage_status": {k: v["status"] for k, v in coverage.items()},
    }


if __name__ == "__main__":
    summary = run_five_country_pipeline(force_refresh=False)
    print(json.dumps(summary, indent=2))
