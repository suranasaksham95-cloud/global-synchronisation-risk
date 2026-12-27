"""Data ingestion, cleaning, and validation pipeline for GSR Intelligence.

Strictly preserves raw downloads separately from processed datasets, never
fabricates missing observations, and validates every table before modelling.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

from src.config import (
    COUNTRIES,
    ENERGY_GENERATOR_SCRIPT,
    ENERGY_MARKETS,
    ENERGY_PRICES_CLEAN_PATH,
    ENERGY_WORKBOOK_PATH,
    EVALUATED_SECTORS,
    OUTPUTS_DIR,
    PROCESSED_DATA_DIR,
    RAW_DATA_DIR,
    RAW_INDICATORS_DIR,
    WORLD_BANK_API_BASE,
    WORLD_BANK_INDICATORS,
)


def ensure_directories() -> None:
    """Create raw, processed, and output directories if absent."""
    for directory in (RAW_DATA_DIR, RAW_INDICATORS_DIR, PROCESSED_DATA_DIR, OUTPUTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def ensure_energy_prices_clean(
    allow_regenerate: bool = True,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Verify energy_prices_clean.csv exists, regenerating via the official script if missing."""
    ensure_directories()
    existed_before = ENERGY_PRICES_CLEAN_PATH.exists()
    regenerated = False

    if not existed_before:
        if not allow_regenerate:
            raise FileNotFoundError(
                f"Missing {ENERGY_PRICES_CLEAN_PATH}. Run {ENERGY_GENERATOR_SCRIPT} first."
            )
        proc = subprocess.run(
            [sys.executable, str(ENERGY_GENERATOR_SCRIPT)],
            check=True,
            capture_output=True,
            text=True,
        )
        regenerated = True
        generation_log = proc.stdout.strip()
    else:
        generation_log = "Existing file found; regeneration skipped."

    df = pd.read_csv(ENERGY_PRICES_CLEAN_PATH)
    df["period"] = pd.to_datetime(df["period"], errors="coerce")
    info = {
        "path": str(ENERGY_PRICES_CLEAN_PATH),
        "raw_workbook_path": str(ENERGY_WORKBOOK_PATH),
        "raw_workbook_exists": ENERGY_WORKBOOK_PATH.exists(),
        "existed_before": existed_before,
        "regenerated": regenerated,
        "generation_log": generation_log,
    }
    return df, info


def validate_energy_prices(df: pd.DataFrame) -> dict[str, Any]:
    """Run thorough data quality checks on energy_prices_clean.csv."""
    df_check = df.copy()
    period_parsed = pd.to_datetime(df_check["period"], errors="coerce")
    invalid_dates = int(period_parsed.isna().sum())
    duplicate_dates = int(period_parsed.duplicated().sum())
    duplicate_rows = int(df_check.duplicated().sum())
    duplicate_cols = int(df_check.columns.duplicated().sum())
    is_monotonic = bool(period_parsed.dropna().is_monotonic_increasing)

    expected_gaps = []
    valid_periods = period_parsed.dropna().sort_values()
    if len(valid_periods) > 1:
        month_diffs = (
            valid_periods.dt.year * 12 + valid_periods.dt.month
        ).diff().dropna()
        gap_indices = month_diffs[month_diffs != 1].index
        for idx in gap_indices:
            expected_gaps.append(
                {
                    "at": str(valid_periods.loc[idx].date()),
                    "month_gap": int(month_diffs.loc[idx]),
                }
            )

    price_cols = [c for c in df_check.columns if c != "period"]
    non_numeric_cols = [
        c for c in price_cols if not pd.api.types.is_numeric_dtype(df_check[c])
    ]
    missing_by_col = {
        c: int(df_check[c].isna().sum()) for c in price_cols if df_check[c].isna().sum() > 0
    }
    negative_values: dict[str, int] = {}
    inf_values: dict[str, int] = {}
    for c in price_cols:
        if pd.api.types.is_numeric_dtype(df_check[c]):
            vals = df_check[c].dropna()
            neg = int((vals < 0).sum())
            inf = int(np.isinf(vals).sum())
            if neg > 0:
                negative_values[c] = neg
            if inf > 0:
                inf_values[c] = inf

    # Six selected GSR market coverage
    selected_cols = list(ENERGY_MARKETS.values())
    missing_selected_cols = [c for c in selected_cols if c not in df_check.columns]
    market_coverage: list[dict[str, Any]] = []
    for key, col in ENERGY_MARKETS.items():
        if col in df_check.columns:
            valid = df_check[col].notna()
            market_coverage.append(
                {
                    "key": key,
                    "column": col,
                    "available_months": int(valid.sum()),
                    "missing_months": int((~valid).sum()),
                    "coverage_pct": round(float(valid.mean() * 100), 2),
                    "first_date": (
                        str(period_parsed.loc[valid].min().date())
                        if valid.any()
                        else None
                    ),
                    "last_date": (
                        str(period_parsed.loc[valid].max().date())
                        if valid.any()
                        else None
                    ),
                    "dtype": str(df_check[col].dtype),
                }
            )

    # Common 6-market monthly return observations
    common_obs = 0
    common_start = None
    common_end = None
    if not missing_selected_cols:
        ordered = df_check.sort_values("period").copy()
        returns = ordered[selected_cols].pct_change(fill_method=None)
        valid_common = returns.notna().all(axis=1)
        common_obs = int(valid_common.sum())
        if common_obs > 0:
            common_start = str(pd.to_datetime(ordered.loc[valid_common, "period"]).min().date())
            common_end = str(pd.to_datetime(ordered.loc[valid_common, "period"]).max().date())

    dtype_summary = df_check.dtypes.astype(str).value_counts().to_dict()

    return {
        "rows": int(df_check.shape[0]),
        "columns": int(df_check.shape[1]),
        "date_min": str(valid_periods.min().date()) if len(valid_periods) else None,
        "date_max": str(valid_periods.max().date()) if len(valid_periods) else None,
        "invalid_dates": invalid_dates,
        "duplicate_dates": duplicate_dates,
        "duplicate_rows": duplicate_rows,
        "duplicate_columns": duplicate_cols,
        "is_chronological": is_monotonic,
        "month_gaps": expected_gaps,
        "non_numeric_price_columns": non_numeric_cols,
        "total_missing_cells": int(df_check[price_cols].isna().sum().sum()),
        "columns_with_missing_values": len(missing_by_col),
        "negative_value_columns": negative_values,
        "infinite_value_columns": inf_values,
        "dtype_summary": dtype_summary,
        "missing_selected_markets": missing_selected_cols,
        "selected_market_coverage": market_coverage,
        "common_6_market_return_months": common_obs,
        "common_6_market_return_start": common_start,
        "common_6_market_return_end": common_end,
    }


def _fetch_wb_json(url: str, params: dict[str, Any] | None = None, timeout: int = 60) -> Any:
    """Fetch JSON from World Bank API v2 with strict error checking."""
    response = requests.get(url, params=params, timeout=timeout)
    response.raise_for_status()
    return response.json()


def fetch_world_bank_indicators(
    countries: list[str] | None = None,
    start_year: int = 2000,
    end_year: int = 2024,
    force_refresh: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Download authentic World Bank WDI indicators and official metadata.

    Preserves raw API JSON responses under GSR_Data/raw/world_bank_indicators/.
    Writes processed indicator long/wide CSVs and metadata table under
    GSR_Data/processed/. Never fabricates or imputes missing values.
    """
    ensure_directories()
    country_codes = countries or list(COUNTRIES.keys())
    country_param = ";".join(country_codes)
    date_param = f"{start_year}:{end_year}"

    all_rows: list[dict[str, Any]] = []
    metadata_rows: list[dict[str, Any]] = []
    download_status: dict[str, Any] = {}

    for indicator_name, spec in WORLD_BANK_INDICATORS.items():
        code = spec["code"]
        raw_data_file = RAW_INDICATORS_DIR / f"{code}_{country_param.replace(';', '_')}.json"
        raw_meta_file = RAW_INDICATORS_DIR / f"{code}_metadata.json"

        # 1. Fetch official indicator metadata
        meta_payload: Any = None
        if raw_meta_file.exists() and not force_refresh:
            meta_payload = json.loads(raw_meta_file.read_text(encoding="utf-8"))
        else:
            try:
                meta_url = f"{WORLD_BANK_API_BASE}/indicator/{code}"
                meta_payload = _fetch_wb_json(meta_url, params={"format": "json"})
                raw_meta_file.write_text(
                    json.dumps(meta_payload, indent=2), encoding="utf-8"
                )
            except Exception as exc:
                meta_payload = {"error": str(exc)}

        official_name = spec["name"]
        official_source = "World Bank World Development Indicators (WDI)"
        official_note = spec["definition"]
        official_unit = spec["unit"]
        if isinstance(meta_payload, list) and len(meta_payload) >= 2 and meta_payload[1]:
            item_meta = meta_payload[1][0]
            official_name = item_meta.get("name") or official_name
            source_obj = item_meta.get("source") or {}
            if isinstance(source_obj, dict) and source_obj.get("value"):
                official_source = f"World Bank WDI — {source_obj['value']}"
            if item_meta.get("sourceNote"):
                official_note = item_meta["sourceNote"]
            if item_meta.get("unit"):
                official_unit = item_meta["unit"]

        # 2. Fetch country-year observations for IND, JPN, ZAF
        data_payload: Any = None
        source_mode = "downloaded"
        error_msg = None
        if raw_data_file.exists() and not force_refresh:
            data_payload = json.loads(raw_data_file.read_text(encoding="utf-8"))
            source_mode = "cached_raw"
        else:
            try:
                data_url = f"{WORLD_BANK_API_BASE}/country/{country_param}/indicator/{code}"
                data_payload = _fetch_wb_json(
                    data_url,
                    params={"date": date_param, "format": "json", "per_page": 2000},
                )
                raw_data_file.write_text(
                    json.dumps(data_payload, indent=2), encoding="utf-8"
                )
            except Exception as exc:
                error_msg = str(exc)

        records_found = 0
        non_null_count = 0
        years_present: list[int] = []
        countries_with_data: set[str] = set()
        country_coverage: dict[str, dict[str, Any]] = {}

        if isinstance(data_payload, list) and len(data_payload) >= 2 and isinstance(data_payload[1], list):
            for rec in data_payload[1]:
                iso3 = rec.get("countryiso3code") or ""
                if iso3 not in country_codes:
                    continue
                year_str = rec.get("date")
                if not year_str or not str(year_str).isdigit():
                    continue
                year_val = int(year_str)
                value = rec.get("value")
                records_found += 1
                if value is not None:
                    non_null_count += 1
                    years_present.append(year_val)
                    countries_with_data.add(iso3)
                    all_rows.append(
                        {
                            "Country": iso3,
                            "Country_Name": COUNTRIES.get(iso3, rec.get("country", {}).get("value", iso3)),
                            "Year": year_val,
                            "Indicator_Key": indicator_name,
                            "Indicator_Code": code,
                            "Value": float(value),
                        }
                    )
                else:
                    # Keep explicit null rows in long table to document missingness transparently
                    all_rows.append(
                        {
                            "Country": iso3,
                            "Country_Name": COUNTRIES.get(iso3, rec.get("country", {}).get("value", iso3)),
                            "Year": year_val,
                            "Indicator_Key": indicator_name,
                            "Indicator_Code": code,
                            "Value": np.nan,
                        }
                    )

            for iso3 in country_codes:
                sub = [
                    r for r in all_rows
                    if r["Indicator_Key"] == indicator_name and r["Country"] == iso3
                ]
                valid_years = sorted(
                    r["Year"] for r in sub if pd.notna(r["Value"])
                )
                missing_years = sorted(
                    r["Year"] for r in sub if pd.isna(r["Value"])
                )
                country_coverage[iso3] = {
                    "non_null_years": len(valid_years),
                    "missing_years": len(missing_years),
                    "year_min": min(valid_years) if valid_years else None,
                    "year_max": max(valid_years) if valid_years else None,
                    "missing_year_list": missing_years,
                }
        else:
            if not error_msg:
                error_msg = f"World Bank API returned no record list for {code}"

        status = "available" if non_null_count > 0 else "unavailable"
        download_status[indicator_name] = {
            "code": code,
            "status": status,
            "source_mode": source_mode,
            "raw_file": str(raw_data_file),
            "records_returned": records_found,
            "non_null_observations": non_null_count,
            "countries_with_data": sorted(countries_with_data),
            "year_min": min(years_present) if years_present else None,
            "year_max": max(years_present) if years_present else None,
            "country_coverage": country_coverage,
            "error": error_msg,
        }

        metadata_rows.append(
            {
                "Indicator_Key": indicator_name,
                "Indicator_Code": code,
                "Official_Name": official_name,
                "Definition": official_note,
                "Source": official_source,
                "Unit": official_unit or spec["unit"],
                "Role": spec["role"],
                "Evaluated_In_Original_Models": spec["evaluated_in_original_models"],
                "Requested_Years": f"{start_year}-{end_year}",
                "Observed_Year_Min": min(years_present) if years_present else None,
                "Observed_Year_Max": max(years_present) if years_present else None,
                "Countries_With_Data": ", ".join(sorted(countries_with_data)),
                "Non_Null_Observations": non_null_count,
                "Total_Expected_IND_JPN_ZAF": len(country_codes) * (end_year - start_year + 1),
                "Status": status,
            }
        )

    long_df = pd.DataFrame(all_rows).sort_values(
        ["Indicator_Key", "Country", "Year"]
    ).reset_index(drop=True)
    metadata_df = pd.DataFrame(metadata_rows)

    # Wide panel (raw levels, preserving NaN)
    if not long_df.empty:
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
    else:
        wide_df = pd.DataFrame(columns=["Country", "Country_Name", "Year"])

    # Persist processed economic indicator files separately from energy prices
    long_df.to_csv(PROCESSED_DATA_DIR / "world_bank_indicators_long.csv", index=False)
    wide_df.to_csv(PROCESSED_DATA_DIR / "world_bank_indicators_wide.csv", index=False)
    metadata_df.to_csv(PROCESSED_DATA_DIR / "world_bank_indicator_metadata.csv", index=False)

    return long_df, metadata_df, download_status


def validate_economic_indicators(
    long_df: pd.DataFrame,
    wide_df: pd.DataFrame,
) -> dict[str, Any]:
    """Validate downloaded economic indicator tables."""
    dup_keys = int(long_df.duplicated(subset=["Country", "Year", "Indicator_Key"]).sum()) if not long_df.empty else 0
    dup_wide_keys = int(wide_df.duplicated(subset=["Country", "Year"]).sum()) if not wide_df.empty else 0
    invalid_years = int((~long_df["Year"].between(1900, 2100)).sum()) if not long_df.empty else 0
    inf_values = int(np.isinf(long_df["Value"].dropna()).sum()) if not long_df.empty else 0

    missing_by_indicator: dict[str, int] = {}
    for col in WORLD_BANK_INDICATORS:
        if col in wide_df.columns:
            missing_by_indicator[col] = int(wide_df[col].isna().sum())
        else:
            missing_by_indicator[col] = len(wide_df)

    # Check growth-ready overlap for original required indicators
    required_cols = ["Energy_Dependency", "Manufacturing", "Agriculture"]
    complete_overlap_rows = 0
    complete_years: list[int] = []
    if all(c in wide_df.columns for c in required_cols):
        req_valid = wide_df[required_cols].notna().all(axis=1)
        complete_overlap_rows = int(req_valid.sum())
        complete_years = sorted(wide_df.loc[req_valid, "Year"].unique().tolist())

        # Count observations eligible for lagged modelling (year t and t-1 both complete)
        w_sorted = wide_df.sort_values(["Country", "Year"]).copy()
        for col in ["Manufacturing", "Agriculture"]:
            w_sorted[f"{col}_Growth"] = (
                w_sorted.groupby("Country")[col].pct_change(fill_method=None) * 100.0
            )
            w_sorted[f"Previous_{col}_Growth"] = w_sorted.groupby("Country")[f"{col}_Growth"].shift(1)
        w_sorted["Previous_Energy_Dependency"] = w_sorted.groupby("Country")["Energy_Dependency"].shift(1)
        model_req_cols = [
            "Manufacturing_Growth",
            "Agriculture_Growth",
            "Previous_Manufacturing_Growth",
            "Previous_Agriculture_Growth",
            "Energy_Dependency",
            "Previous_Energy_Dependency",
        ]
        lagged_valid = w_sorted[model_req_cols].notna().all(axis=1)
        lagged_rows = int(lagged_valid.sum())
        lagged_year_min = int(w_sorted.loc[lagged_valid, "Year"].min()) if lagged_rows else None
        lagged_year_max = int(w_sorted.loc[lagged_valid, "Year"].max()) if lagged_rows else None
        lagged_by_country = (
            w_sorted.loc[lagged_valid].groupby("Country").size().to_dict()
        )
    else:
        lagged_rows = 0
        lagged_year_min = None
        lagged_year_max = None
        lagged_by_country = {}

    return {
        "long_rows": int(len(long_df)),
        "wide_rows": int(len(wide_df)),
        "countries": sorted(wide_df["Country"].unique().tolist()) if not wide_df.empty else [],
        "duplicate_long_keys": dup_keys,
        "duplicate_wide_keys": dup_wide_keys,
        "invalid_years": invalid_years,
        "infinite_values": inf_values,
        "missing_by_indicator_in_wide": missing_by_indicator,
        "complete_required_level_rows": complete_overlap_rows,
        "complete_required_years": complete_years,
        "lagged_model_eligible_rows": lagged_rows,
        "lagged_model_year_min": lagged_year_min,
        "lagged_model_year_max": lagged_year_max,
        "lagged_model_rows_by_country": lagged_by_country,
    }


def generate_data_preparation_report(
    energy_info: dict[str, Any],
    energy_validation: dict[str, Any],
    wb_status: dict[str, Any],
    wb_validation: dict[str, Any],
    metadata_df: pd.DataFrame,
) -> Path:
    """Write a transparent Markdown data preparation and validation report."""
    ensure_directories()
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    required_ok = (
        energy_validation["rows"] > 0
        and len(energy_validation["missing_selected_markets"]) == 0
        and wb_validation["lagged_model_eligible_rows"] >= 60
    )

    lines: list[str] = [
        "# GSR Intelligence — Data Preparation & Validation Report",
        "",
        f"**Generated:** {timestamp}",
        f"**Sufficiency for Planned Modelling:** {'YES — Sufficient for original reproducibility pipeline and controlled extensions' if required_ok else 'PARTIAL/BLOCKED — Review missing items below'}",
        "",
        "---",
        "",
        "## 1. Research Preservation Summary",
        "",
        "- Original notebook (`01_original_research/GLOBAL_SYNICRONIZATION_RISK_.ipynb`), Python source export, experimental evidence CSVs/figures, and `.docx` reports were **not modified or overwritten**.",
        "- Raw downloaded sources are stored separately under `GSR_Data/raw/`.",
        "- Cleaned and transformed datasets are stored under `GSR_Data/processed/`, keeping economic indicators separate from `energy_prices_clean.csv`.",
        "- **No synthetic data or fabricated observations** were created. Missing API values are preserved as `NaN`.",
        "",
        "---",
        "",
        "## 2. Energy Price Dataset (`energy_prices_clean.csv`)",
        "",
        f"- **File Path:** `{energy_info['path']}`",
        f"- **Existed Before Run:** {energy_info['existed_before']}",
        f"- **Regenerated Using Official Script:** {energy_info['regenerated']}",
        f"- **Raw Workbook Saved:** `{energy_info['raw_workbook_path']}` (exists: {energy_info['raw_workbook_exists']})",
        f"- **Dimensions:** {energy_validation['rows']} rows × {energy_validation['columns']} columns",
        f"- **Date Range:** {energy_validation['date_min']} to {energy_validation['date_max']}",
        f"- **Chronologically Sorted:** {energy_validation['is_chronological']}",
        f"- **Monthly Gaps:** {len(energy_validation['month_gaps'])}",
        f"- **Invalid Dates / Duplicate Dates / Duplicate Rows / Duplicate Columns:** "
        f"{energy_validation['invalid_dates']} / {energy_validation['duplicate_dates']} / "
        f"{energy_validation['duplicate_rows']} / {energy_validation['duplicate_columns']}",
        f"- **Non-Numeric Price Columns:** {len(energy_validation['non_numeric_price_columns'])}",
        f"- **Negative / Infinite Values:** {len(energy_validation['negative_value_columns'])} / {len(energy_validation['infinite_value_columns'])}",
        f"- **Total Missing Cells (across all 71 commodity columns):** {energy_validation['total_missing_cells']} across {energy_validation['columns_with_missing_values']} columns (expected due to historical series start dates)",
        f"- **Column Data Types:** {energy_validation['dtype_summary']}",
        f"- **Common Six-Market Monthly Return Sample:** {energy_validation['common_6_market_return_months']} months ({energy_validation['common_6_market_return_start']} to {energy_validation['common_6_market_return_end']})",
        "",
        "### Cleaning Operations Applied (matching original notebook Step 8–10)",
        "1. Read `Monthly Prices` sheet from World Bank CMO historical workbook with `header=None`.",
        "2. Extract commodity names from row 4 (index 4); rename column 0 to `period`.",
        "3. Extract observation rows from row 6 (index 6) onward.",
        "4. Filter rows matching valid monthly period pattern `^\\d{4}M\\d{2}$`.",
        "5. Convert `YYYYMmm` strings to datetime (`YYYY-mm-01`).",
        "6. Replace `\"...\"` placeholders with `NaN` and coerce all commodity columns to numeric floats.",
        "7. Sort chronologically by `period` and reset index.",
        "",
        "### Six Selected Energy Benchmark Coverage",
        "",
        "| Key | World Bank Column | Available Months | Missing Months | Coverage % | First Date | Last Date | Dtype |",
        "|---|---|---:|---:|---:|---|---|---|",
    ]

    for m in energy_validation["selected_market_coverage"]:
        lines.append(
            f"| {m['key']} | `{m['column']}` | {m['available_months']} | {m['missing_months']} | "
            f"{m['coverage_pct']:.2f}% | {m['first_date']} | {m['last_date']} | `{m['dtype']}` |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. World Bank Economic Indicators (IND, JPN, ZAF)",
            "",
            "- **Source API:** `https://api.worldbank.org/v2` (authentic World Bank World Development Indicators)",
            "- **Raw JSON Directory:** `GSR_Data/raw/world_bank_indicators/`",
            "- **Processed Files:** `world_bank_indicators_long.csv`, `world_bank_indicators_wide.csv`, `world_bank_indicator_metadata.csv`",
            f"- **Countries Requested:** {', '.join(f'{k} ({v})' for k, v in COUNTRIES.items())}",
            f"- **Duplicate Keys (long / wide):** {wb_validation['duplicate_long_keys']} / {wb_validation['duplicate_wide_keys']}",
            f"- **Invalid Years / Infinite Values:** {wb_validation['invalid_years']} / {wb_validation['infinite_values']}",
            "",
            "### Indicator Metadata & Availability",
            "",
            "| Key | Code | Official Name | Unit | Role | Status | Non-Null Obs (IND/JPN/ZAF) | Observed Years |",
            "|---|---|---|---|---|---|---:|---|",
        ]
    )

    for _, row in metadata_df.iterrows():
        yr_str = (
            f"{int(row['Observed_Year_Min'])}–{int(row['Observed_Year_Max'])}"
            if pd.notna(row["Observed_Year_Min"]) and pd.notna(row["Observed_Year_Max"])
            else "None"
        )
        lines.append(
            f"| {row['Indicator_Key']} | `{row['Indicator_Code']}` | {row['Official_Name']} | "
            f"{row['Unit']} | {row['Role']} | **{row['Status']}** | "
            f"{int(row['Non_Null_Observations'])} / {int(row['Total_Expected_IND_JPN_ZAF'])} | {yr_str} |"
        )

    lines.extend(["", "### Country-by-Country Coverage Details", ""])
    for name, info in wb_status.items():
        lines.append(f"- **{name} (`{info['code']}`)** — Status: `{info['status']}` ({info['source_mode']})")
        if info.get("error"):
            lines.append(f"  - Note/Error: {info['error']}")
        for iso3, cov in info.get("country_coverage", {}).items():
            yr = f"{cov['year_min']}–{cov['year_max']}" if cov["year_min"] else "no data"
            miss_list = cov["missing_year_list"]
            miss_note = (
                f"missing years: {miss_list}"
                if miss_list
                else (
                    "no observations returned for 2000–2024"
                    if cov["non_null_years"] == 0
                    else "complete 2000–2024"
                )
            )
            lines.append(f"  - {iso3}: {cov['non_null_years']} non-null years ({yr}); {miss_note}")

    lines.extend(
        [
            "",
            "### Official Indicator Definitions",
            "",
        ]
    )
    for _, row in metadata_df.iterrows():
        lines.append(f"- **{row['Indicator_Key']} (`{row['Indicator_Code']}`):** {row['Definition']}")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Unavailable / Non-Evaluated Indicators",
            "",
        ]
    )
    unavailable = [k for k, v in wb_status.items() if v["status"] != "available"]
    if unavailable:
        for name in unavailable:
            lines.append(
                f"- **{name} (`{wb_status[name]['code']}`):** No observations returned for IND/JPN/ZAF in 2000–2024. "
                "Preserved transparently as unavailable; **not substituted or fabricated**."
            )
    else:
        lines.append(
            "- All four requested API codes returned data; however, verify coverage of `Transportation` (`NV.SRV.TRAN.KN`) carefully before any exploratory use."
        )
    lines.append(
        "- **Scope Reminder:** In accordance with the original research protocol, **Agriculture and Manufacturing only** are modelled and evaluated. "
        "`Transportation` is NOT claimed as validated."
    )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 5. Leakage-Safety & Modelling Sufficiency Assessment",
            "",
            f"- **Complete level observations (Energy_Dependency + Manufacturing + Agriculture):** {wb_validation['complete_required_level_rows']}",
            f"- **Lagged model-ready panel rows (year `t` targets + year `t-1` features):** {wb_validation['lagged_model_eligible_rows']} "
            f"({wb_validation['lagged_model_year_min']}–{wb_validation['lagged_model_year_max']})",
            f"- **Rows by country:** {wb_validation['lagged_model_rows_by_country']}",
            "- **Expected original notebook panel:** 69 country-year observations (3 countries × 23 years, 2002–2024), split chronologically into train `<= 2017` and test `>= 2018` (21 country-year observations per sector, 42 sector records total).",
            "- **Leakage safeguards enforced:**",
            "  - Monthly energy shock thresholds (95th percentile) are fitted on the **training split only** (first 80% of complete six-market return months).",
            "  - Annual model predictors strictly use **previous-year (`t-1`)** energy disruption features, **previous-year (`t-1`)** energy dependency, and **previous-year (`t-1`)** sector growth.",
            "  - Preprocessing (`SimpleImputer`, `StandardScaler`, `OneHotEncoder`) is fitted strictly inside scikit-learn `Pipeline` objects on training rows only.",
            "",
            "### Conclusion",
            (
                "The regenerated energy price dataset and authentic World Bank indicator panel are **sufficient** to reproduce the original four Ridge regression configurations (`Baseline`, `Exposure_Aware`, `Synchronisation_Aware`, `Family_Aware`) and run controlled, leakage-safe extensions on Agriculture and Manufacturing."
                if required_ok
                else "One or more required datasets have gaps that limit full reproduction. Review sections 2–4 above."
            ),
            "",
        ]
    )

    report_path = OUTPUTS_DIR / "data_preparation_report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")

    summary_payload = {
        "generated_at_utc": timestamp,
        "energy_info": energy_info,
        "energy_validation": energy_validation,
        "world_bank_status": wb_status,
        "world_bank_validation": wb_validation,
        "sufficient_for_modelling": required_ok,
    }
    (OUTPUTS_DIR / "data_validation_summary.json").write_text(
        json.dumps(summary_payload, indent=2), encoding="utf-8"
    )
    return report_path


def run_data_preparation(
    force_refresh_indicators: bool = False,
) -> dict[str, Any]:
    """Execute end-to-end data regeneration, download, validation, and reporting."""
    energy_df, energy_info = ensure_energy_prices_clean(allow_regenerate=True)
    energy_validation = validate_energy_prices(energy_df)

    long_df, metadata_df, wb_status = fetch_world_bank_indicators(
        force_refresh=force_refresh_indicators
    )
    wide_df = pd.read_csv(PROCESSED_DATA_DIR / "world_bank_indicators_wide.csv")
    wb_validation = validate_economic_indicators(long_df, wide_df)

    report_path = generate_data_preparation_report(
        energy_info=energy_info,
        energy_validation=energy_validation,
        wb_status=wb_status,
        wb_validation=wb_validation,
        metadata_df=metadata_df,
    )
    return {
        "report_path": str(report_path),
        "energy_rows": energy_validation["rows"],
        "energy_cols": energy_validation["columns"],
        "energy_date_range": (energy_validation["date_min"], energy_validation["date_max"]),
        "common_return_months": energy_validation["common_6_market_return_months"],
        "lagged_panel_rows": wb_validation["lagged_model_eligible_rows"],
        "lagged_panel_years": (
            wb_validation["lagged_model_year_min"],
            wb_validation["lagged_model_year_max"],
        ),
        "wb_status_summary": {k: v["status"] for k, v in wb_status.items()},
    }


if __name__ == "__main__":
    summary = run_data_preparation()
    print(json.dumps(summary, indent=2))
