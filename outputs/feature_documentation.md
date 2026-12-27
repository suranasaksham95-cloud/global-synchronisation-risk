# GSR Intelligence — Feature Documentation

Every predictor used in the modelling pipeline is strictly lagged (`Year - 1` or `Year - 2`) to eliminate target leakage.

## 1. Three Distinct GSR Definitions (Kept Separate)

1. **Six-Market Monthly GSR Score (`Six_Market_GSR`):** `(Markets_In_Disruption / 6) * 100`. Counts how many of the six benchmarks (`Crude oil, Brent`, `Natural gas, US`, `Natural gas, Europe`, `Coal, Australian`, `Coal, South African **`, `Liquefied natural gas, Japan`) exceed their **training-only 95th-percentile** monthly return.
2. **Four-Bucket Family-Balanced Monthly GSR Score (`Family_Balanced_GSR_4Bucket`):** Equal 25% weights for **Oil** (Brent), **Natural Gas** (US or EU), **Coal** (AU or ZA), and **LNG** (Japan).
3. **Three-Family Annual Modelling Features:** Groups Japan LNG into **Natural Gas**, yielding annual shock-month counts for **Oil**, **Natural Gas (incl. LNG)**, and **Coal**.

## 2. Target Variables (Evaluated Sectors Only)

| Target | Formula | Source Indicator | Scope |
|---|---|---|---|
| `Agriculture_Growth` | `(Ag_t / Ag_{t-1} - 1) * 100` | World Bank `NV.AGR.TOTL.KN` | IND, JPN, ZAF (2002–2024) |
| `Manufacturing_Growth` | `(Mfg_t / Mfg_{t-1} - 1) * 100` | World Bank `NV.IND.MANF.KN` | IND, JPN, ZAF (2002–2024) |
| *(Excluded)* Transportation | World Bank `NV.SRV.TRAN.KN` | Returned 0/75 observations | **Not modelled / not validated** |

## 3. Original Four Model Feature Sets (`Ridge(alpha=1.0)`)

| Model | Numeric Features (all `t-1`) | Categorical |
|---|---|---|
| `Baseline` | `Previous_{sector}_Growth` | `Country` (one-hot) |
| `Exposure_Aware` | `Previous_{sector}_Growth`, `Previous_Energy_Dependency`, `Previous_Year_Shocks` | `Country` (one-hot) |
| `Synchronisation_Aware` | `Previous_{sector}_Growth`, `Previous_Energy_Dependency`, `Previous_Year_Shocks`, `Previous_Year_Multi_Shocks`, `Previous_Year_Average_Shocks` | `Country` (one-hot) |
| `Family_Aware` | `Previous_{sector}_Growth`, `Previous_Energy_Dependency`, `Previous_Year_Shocks`, `Previous_Oil_Shock_Months`, `Previous_Gas_Shock_Months`, `Previous_Coal_Shock_Months`, `Previous_Multi_Family_Shock_Months`, `Previous_All_3_Family_Shock_Months` | `Country` (one-hot) |

## 4. Controlled Extension Feature Sets (Separate Track)

| Model | Numeric Features (strictly lagged) | Categorical |
|---|---|---|
| `Ext_Volatility_Aware` | `Previous_{sector}_Growth`, `Previous_Energy_Dependency`, `Previous_Year_Energy_Volatility` | `Country` (one-hot) |
| `Ext_Persistence_Aware` | `Previous_{sector}_Growth`, `Previous_Energy_Dependency`, `Previous_Year_Shocks`, `Previous_Year_Shock_Persistence`, `Lag2_Year_Shocks` | `Country` (one-hot) |
| `Ext_Cooccurrence_4Bucket` | `Previous_{sector}_Growth`, `Previous_Energy_Dependency`, `Previous_Year_Mean_4Bucket_GSR`, `Previous_Year_Cooccurrence_Rate` | `Country` (one-hot) |

## 5. Feature Definitions

- `Previous_<Sector>_Growth`: Prior-year real value-added growth (%) for the target sector.
- `Previous_Energy_Dependency`: Prior-year net energy imports (% of energy use; negative = net exporter). World Bank `EG.IMP.CONS.ZS`.
- `Previous_Year_Shocks`: Total market-month disruption events across all 6 benchmarks during year `t-1` (0–72).
- `Previous_Year_Multi_Shocks`: Months in year `t-1` with ≥ 2 benchmarks simultaneously in disruption (0–12).
- `Previous_Year_Average_Shocks`: Mean count of disrupted benchmarks per month in year `t-1` (0–6).
- `Previous_Oil_Shock_Months`, `Previous_Gas_Shock_Months`, `Previous_Coal_Shock_Months`: Months in `t-1` where each of the 3 energy families experienced ≥ 1 benchmark shock (0–12).
- `Previous_Multi_Family_Shock_Months`: Months in `t-1` with ≥ 2 energy families shocked simultaneously (0–12).
- `Previous_All_3_Family_Shock_Months`: Months in `t-1` where Oil, Natural Gas (incl. LNG), and Coal were all shocked simultaneously (0–12).
- `Previous_Year_Energy_Volatility` *(extension)*: Cross-market mean of within-year monthly return standard deviations in `t-1`.
- `Previous_Year_Shock_Persistence` *(extension)*: Longest consecutive run of months with ≥ 1 benchmark in disruption during `t-1`.
- `Lag2_Year_Shocks` *(extension)*: Total market-month disruptions from year `t-2`.
- `Previous_Year_Mean_4Bucket_GSR` *(extension)*: Annual mean of the four-bucket family-balanced monthly GSR score in `t-1`.
- `Previous_Year_Cooccurrence_Rate` *(extension)*: Fraction of months in `t-1` with ≥ 2 simultaneous benchmark shocks.
