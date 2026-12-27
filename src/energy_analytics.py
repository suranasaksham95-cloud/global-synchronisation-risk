"""Energy-market analytics, shock detection, synchronisation, and lead-lag module.

Explicitly distinguishes all three GSR definitions from the original research:
1. Six-market monthly GSR score (fraction of 6 benchmarks in disruption, 0–100).
2. Four-bucket family-balanced monthly GSR score (Oil, Natural Gas, Coal, LNG; 0–100).
3. Three-family annual modelling features (Oil, Natural Gas incl. LNG, Coal).

All held-out shock detection uses training-period 95th-percentile thresholds only.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.config import (
    ENERGY_MARKETS,
    ENERGY_PRICES_CLEAN_PATH,
    ENERGY_TRAIN_FRACTION,
    FOUR_BUCKET_FAMILIES,
    MARKET_LABELS,
    SHOCK_QUANTILE,
    THREE_FAMILY_MAP,
)


def load_energy_prices(path=ENERGY_PRICES_CLEAN_PATH) -> pd.DataFrame:
    """Load and chronologically sort cleaned World Bank monthly commodity prices."""
    df = pd.read_csv(path)
    df["period"] = pd.to_datetime(df["period"])
    df = df.sort_values("period").reset_index(drop=True)
    return df


def compute_market_returns_and_volatility(
    energy_df: pd.DataFrame,
    rolling_window: int = 12,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Compute monthly % returns and rolling volatility on common 6-market history.

    Returns:
        prices_common: Monthly price levels on common non-null return dates.
        returns_common: Monthly % changes (e.g., 10.0 = +10%) for the 6 benchmarks.
        volatility_common: Rolling standard deviation of monthly % returns.
    """
    cols = list(ENERGY_MARKETS.values())
    ordered = energy_df.sort_values("period").set_index("period")
    returns_pct = ordered[cols].pct_change(fill_method=None) * 100.0
    common_mask = returns_pct.notna().all(axis=1)

    returns_common = returns_pct.loc[common_mask].copy()
    prices_common = ordered.loc[common_mask, cols].copy()
    # Strictly backward-looking rolling window (no centering / future lookahead)
    volatility_common = returns_common.rolling(
        window=rolling_window, min_periods=max(3, rolling_window // 2)
    ).std()
    return prices_common, returns_common, volatility_common


def split_energy_chronologically(
    returns_common: pd.DataFrame,
    train_fraction: float = ENERGY_TRAIN_FRACTION,
) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Chronological train/test split of common monthly return observations."""
    split_pos = int(len(returns_common) * train_fraction)
    train_df = returns_common.iloc[:split_pos].copy()
    test_df = returns_common.iloc[split_pos:].copy()
    return train_df, test_df, split_pos


def compute_training_only_thresholds(
    train_returns: pd.DataFrame,
    quantile: float = SHOCK_QUANTILE,
) -> pd.Series:
    """Compute positive monthly shock thresholds strictly from the training split."""
    return train_returns.quantile(quantile)


def detect_monthly_shocks(
    returns_common: pd.DataFrame,
    thresholds: pd.Series,
    split_pos: int,
) -> pd.DataFrame:
    """Flag monthly positive price shocks using provided (training-only) thresholds.

    Computes both:
    - Six-market monthly GSR score (0–100)
    - Four-bucket family-balanced monthly GSR score (0–100)
    - Three-family annual indicator flags (Oil, Natural_Gas_Incl_LNG, Coal)
    """
    cols = list(ENERGY_MARKETS.values())
    flags = pd.DataFrame(index=returns_common.index)
    for col in cols:
        flags[col] = (returns_common[col] > thresholds[col]).astype(int)

    flags["Markets_In_Disruption"] = flags[cols].sum(axis=1)
    flags["Six_Market_GSR"] = (flags["Markets_In_Disruption"] / len(cols)) * 100.0

    # Four-bucket family-balanced monthly GSR score (Step 25.2)
    bucket_cols = []
    for bucket, members in FOUR_BUCKET_FAMILIES.items():
        b_col = f"Bucket4_{bucket}"
        flags[b_col] = flags[members].max(axis=1)
        bucket_cols.append(b_col)
    flags["Four_Bucket_Families_Shocked"] = flags[bucket_cols].sum(axis=1)
    flags["Family_Balanced_GSR_4Bucket"] = (
        flags["Four_Bucket_Families_Shocked"] / len(bucket_cols)
    ) * 100.0

    # Three-family shock indicators (Step 80: LNG grouped into Natural Gas)
    fam3_cols = []
    for fam, members in THREE_FAMILY_MAP.items():
        f_col = f"Family3_{fam}"
        flags[f_col] = flags[members].max(axis=1)
        fam3_cols.append(f_col)
    flags["Three_Families_Shocked"] = flags[fam3_cols].sum(axis=1)

    flags["Sample_Split"] = np.where(
        np.arange(len(flags)) < split_pos, "Train", "Test"
    )
    flags["Year"] = flags.index.year
    flags.index.name = "Date"
    return flags


def compute_co_occurrence_and_jaccard(
    shock_flags: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Compute pairwise shock counts, conditional probabilities (%), and Jaccard similarity."""
    cols = list(ENERGY_MARKETS.values())
    mat = shock_flags[cols].astype(int)
    counts = mat.T.dot(mat)
    totals = mat.sum(axis=0)
    cond_rate = counts.div(totals.replace(0, np.nan), axis=0) * 100.0

    union = totals.values[:, None] + totals.values[None, :] - counts.values
    jaccard = pd.DataFrame(
        counts.values / np.maximum(union, 1),
        index=cols,
        columns=cols,
    )
    return counts, cond_rate, jaccard


def compute_cross_market_lead_lag(
    returns_common: pd.DataFrame,
    max_lag: int = 3,
    split: str = "full",
    split_pos: int | None = None,
) -> pd.DataFrame:
    """Compute cautious lagged Pearson & Spearman correlations across market pairs.

    Positive lag k means: source_market at month (t - k) correlated with
    target_market at month t. Statistical association is NOT proof of causation.
    """
    cols = list(ENERGY_MARKETS.values())
    if split == "train" and split_pos is not None:
        data = returns_common.iloc[:split_pos]
    elif split == "test" and split_pos is not None:
        data = returns_common.iloc[split_pos:]
    else:
        data = returns_common

    rows: list[dict[str, Any]] = []
    for src in cols:
        for tgt in cols:
            if src == tgt:
                continue
            for lag in range(0, max_lag + 1):
                shifted = data[src].shift(lag)
                pair = pd.concat([shifted, data[tgt]], axis=1).dropna()
                if len(pair) < 24:
                    continue
                s_vals = pair.iloc[:, 0]
                t_vals = pair.iloc[:, 1]
                rows.append(
                    {
                        "Source_Market": MARKET_LABELS[src],
                        "Target_Market": MARKET_LABELS[tgt],
                        "Source_Column": src,
                        "Target_Column": tgt,
                        "Lag_Months": lag,
                        "Observations": len(pair),
                        "Pearson_r": float(s_vals.corr(t_vals, method="pearson")),
                        "Spearman_rho": float(s_vals.corr(t_vals, method="spearman")),
                        "Sample_Scope": split,
                    }
                )
    return pd.DataFrame(rows).sort_values(
        ["Lag_Months", "Pearson_r"], ascending=[True, False]
    ).reset_index(drop=True)


def compute_annual_energy_aggregations(
    shock_flags: pd.DataFrame,
    returns_common: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Aggregate monthly shocks and volatility into annual six-market and three-family tables."""
    market_cols = list(ENERGY_MARKETS.values())

    annual_6 = shock_flags.groupby("Year").agg(
        Months_Observed=("Markets_In_Disruption", "count"),
        Total_Market_Shocks=("Markets_In_Disruption", "sum"),
        Average_Markets_Shocked=("Markets_In_Disruption", "mean"),
        Months_With_Any_Shock=("Markets_In_Disruption", lambda x: int((x >= 1).sum())),
        Months_With_2Plus_Shocks=("Markets_In_Disruption", lambda x: int((x >= 2).sum())),
        Months_With_3Plus_Shocks=("Markets_In_Disruption", lambda x: int((x >= 3).sum())),
        Maximum_Markets_Shocked=("Markets_In_Disruption", "max"),
        Mean_Six_Market_GSR=("Six_Market_GSR", "mean"),
        Mean_Family_Balanced_GSR_4Bucket=("Family_Balanced_GSR_4Bucket", "mean"),
        Max_Shock_Persistence_Run=(
            "Markets_In_Disruption",
            lambda s: _longest_positive_run((s >= 1).to_numpy()),
        ),
    )

    # Extension-only volatility & co-occurrence aggregates (backward-looking, lagged downstream)
    ret_yr = returns_common[market_cols].copy()
    ret_yr["Year"] = ret_yr.index.year
    annual_vol = ret_yr.groupby("Year")[market_cols].std().mean(axis=1)
    annual_6["Mean_Monthly_Return_Volatility"] = annual_vol
    annual_6["Cross_Market_Cooccurrence_Rate"] = (
        annual_6["Months_With_2Plus_Shocks"] / annual_6["Months_Observed"].clip(lower=1)
    )

    # Three-family annual synchronisation table (Step 80)
    annual_3fam = shock_flags.groupby("Year").agg(
        Oil_Shock_Months=("Family3_Oil", "sum"),
        Gas_Shock_Months=("Family3_Natural_Gas", "sum"),
        Coal_Shock_Months=("Family3_Coal", "sum"),
        Months_With_Any_Family_Shock=(
            "Three_Families_Shocked",
            lambda x: int((x >= 1).sum()),
        ),
        Months_With_2Plus_Families=(
            "Three_Families_Shocked",
            lambda x: int((x >= 2).sum()),
        ),
        Months_With_All_3_Families=(
            "Three_Families_Shocked",
            lambda x: int((x == 3).sum()),
        ),
        Maximum_Families_Shocked=("Three_Families_Shocked", "max"),
    )

    return annual_6.reset_index(), annual_3fam.reset_index()


def _longest_positive_run(binary: np.ndarray) -> int:
    """Longest consecutive run of True/1 entries inside an array."""
    best = 0
    current = 0
    for val in binary:
        if val:
            current += 1
            if current > best:
                best = current
        else:
            current = 0
    return best


def run_energy_analytics(
    energy_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Run the complete monthly energy analytics stack with training-only thresholds."""
    df = load_energy_prices() if energy_df is None else energy_df.copy()
    prices_common, returns_common, volatility_common = compute_market_returns_and_volatility(df)
    train_ret, test_ret, split_pos = split_energy_chronologically(returns_common)
    thresholds = compute_training_only_thresholds(train_ret)
    shock_flags = detect_monthly_shocks(returns_common, thresholds, split_pos)
    co_counts, co_rate, jaccard = compute_co_occurrence_and_jaccard(shock_flags)
    lead_lag_train = compute_cross_market_lead_lag(
        returns_common, max_lag=3, split="train", split_pos=split_pos
    )
    lead_lag_full = compute_cross_market_lead_lag(
        returns_common, max_lag=3, split="full", split_pos=split_pos
    )
    annual_6, annual_3fam = compute_annual_energy_aggregations(shock_flags, returns_common)

    threshold_table = pd.DataFrame(
        {
            "Energy_Market": [MARKET_LABELS[c] for c in thresholds.index],
            "Column_Name": thresholds.index.tolist(),
            "Training_95th_Pct_Threshold": thresholds.values,
            "Train_Shock_Months": [
                int(shock_flags.loc[shock_flags["Sample_Split"] == "Train", c].sum())
                for c in thresholds.index
            ],
            "Test_Shock_Months": [
                int(shock_flags.loc[shock_flags["Sample_Split"] == "Test", c].sum())
                for c in thresholds.index
            ],
        }
    )

    # Exploratory distribution across full common history (clearly labelled)
    shock_dist = (
        shock_flags["Markets_In_Disruption"]
        .value_counts()
        .sort_index()
        .rename_axis("Number_of_Markets_in_Disruption")
        .reset_index(name="Months")
    )

    return {
        "prices_common": prices_common,
        "returns_common": returns_common,
        "volatility_common": volatility_common,
        "train_returns": train_ret,
        "test_returns": test_ret,
        "split_pos": split_pos,
        "thresholds": thresholds,
        "threshold_table": threshold_table,
        "shock_flags": shock_flags,
        "shock_distribution": shock_dist,
        "co_occurrence_counts": co_counts,
        "co_occurrence_rate_pct": co_rate,
        "jaccard_matrix": jaccard,
        "lead_lag_train": lead_lag_train,
        "lead_lag_full": lead_lag_full,
        "annual_6_market": annual_6,
        "annual_3_family": annual_3fam,
    }
