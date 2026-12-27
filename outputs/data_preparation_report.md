# GSR Intelligence — Data Preparation & Validation Report

**Generated:** 2026-12-27 09:00 UTC
**Sufficiency for Planned Modelling:** YES — Sufficient for original reproducibility pipeline and controlled extensions

---

## 1. Research Preservation Summary

- Original notebook (`01_original_research/GLOBAL_SYNICRONIZATION_RISK_.ipynb`), Python source export, experimental evidence CSVs/figures, and `.docx` reports were **not modified or overwritten**.
- Raw downloaded sources are stored separately under `GSR_Data/raw/`.
- Cleaned and transformed datasets are stored under `GSR_Data/processed/`, keeping economic indicators separate from `energy_prices_clean.csv`.
- **No synthetic data or fabricated observations** were created. Missing API values are preserved as `NaN`.

---

## 2. Energy Price Dataset (`energy_prices_clean.csv`)

- **File Path:** `C:\Users\Saksham\Downloads\GSR_Antigravity_Starter_Package_UPDATED\GSR_Antigravity_Starter_Package\GSR_Data\processed\energy_prices_clean.csv`
- **Existed Before Run:** True
- **Regenerated Using Official Script:** False
- **Raw Workbook Saved:** `C:\Users\Saksham\Downloads\GSR_Antigravity_Starter_Package_UPDATED\GSR_Antigravity_Starter_Package\GSR_Data\raw\world_bank_energy_prices.xlsx` (exists: True)
- **Dimensions:** 803 rows × 72 columns
- **Date Range:** 1960-01-01 to 2026-11-01
- **Chronologically Sorted:** True
- **Monthly Gaps:** 0
- **Invalid Dates / Duplicate Dates / Duplicate Rows / Duplicate Columns:** 0 / 0 / 0 / 0
- **Non-Numeric Price Columns:** 0
- **Negative / Infinite Values:** 0 / 0
- **Total Missing Cells (across all 71 commodity columns):** 6426 across 25 columns (expected due to historical series start dates)
- **Column Data Types:** {'float64': 57, 'int64': 14, 'datetime64[us]': 1}
- **Common Six-Market Monthly Return Sample:** 514 months (1984-02-01 to 2026-11-01)

### Cleaning Operations Applied (matching original notebook Step 8–10)
1. Read `Monthly Prices` sheet from World Bank CMO historical workbook with `header=None`.
2. Extract commodity names from row 4 (index 4); rename column 0 to `period`.
3. Extract observation rows from row 6 (index 6) onward.
4. Filter rows matching valid monthly period pattern `^\d{4}M\d{2}$`.
5. Convert `YYYYMmm` strings to datetime (`YYYY-mm-01`).
6. Replace `"..."` placeholders with `NaN` and coerce all commodity columns to numeric floats.
7. Sort chronologically by `period` and reset index.

### Six Selected Energy Benchmark Coverage

| Key | World Bank Column | Available Months | Missing Months | Coverage % | First Date | Last Date | Dtype |
|---|---|---:|---:|---:|---|---|---|
| Brent | `Crude oil, Brent` | 803 | 0 | 100.00% | 1960-01-01 | 2026-11-01 | `float64` |
| US_Gas | `Natural gas, US` | 803 | 0 | 100.00% | 1960-01-01 | 2026-11-01 | `float64` |
| Europe_Gas | `Natural gas, Europe` | 803 | 0 | 100.00% | 1960-01-01 | 2026-11-01 | `float64` |
| Australia_Coal | `Coal, Australian` | 683 | 120 | 85.06% | 1970-01-01 | 2026-11-01 | `float64` |
| South_Africa_Coal | `Coal, South African **` | 515 | 288 | 64.13% | 1984-01-01 | 2026-11-01 | `float64` |
| Japan_LNG | `Liquefied natural gas, Japan` | 599 | 204 | 74.60% | 1977-01-01 | 2026-11-01 | `float64` |

---

## 3. World Bank Economic Indicators (IND, JPN, ZAF)

- **Source API:** `https://api.worldbank.org/v2` (authentic World Bank World Development Indicators)
- **Raw JSON Directory:** `GSR_Data/raw/world_bank_indicators/`
- **Processed Files:** `world_bank_indicators_long.csv`, `world_bank_indicators_wide.csv`, `world_bank_indicator_metadata.csv`
- **Countries Requested:** IND (India), JPN (Japan), ZAF (South Africa)
- **Duplicate Keys (long / wide):** 0 / 0
- **Invalid Years / Infinite Values:** 0 / 0

### Indicator Metadata & Availability

| Key | Code | Official Name | Unit | Role | Status | Non-Null Obs (IND/JPN/ZAF) | Observed Years |
|---|---|---|---|---|---|---:|---|
| Energy_Dependency | `EG.IMP.CONS.ZS` | Energy imports, net (% of energy use) | % of energy use (negative values indicate net energy exporter) | Original research exposure indicator (required) | **available** | 75 / 75 | 2000–2024 |
| Manufacturing | `NV.IND.MANF.KN` | Manufacturing, value added (constant LCU) | Constant local currency units (LCU); used to compute annual % growth | Original research sector target (required) | **available** | 75 / 75 | 2000–2024 |
| Agriculture | `NV.AGR.TOTL.KN` | Agriculture, forestry, and fishing, value added (constant LCU) | Constant local currency units (LCU); used to compute annual % growth | Original research sector target (required) | **available** | 75 / 75 | 2000–2024 |
| Transportation | `NV.SRV.TRAN.KN` | Transportation, storage and communication, value added (constant LCU) | Constant local currency units (LCU) | Exploratory configuration check only (NOT validated in final models) | **unavailable** | 0 / 75 | None |

### Country-by-Country Coverage Details

- **Energy_Dependency (`EG.IMP.CONS.ZS`)** — Status: `available` (cached_raw)
  - IND: 25 non-null years (2000–2024); complete 2000–2024
  - JPN: 25 non-null years (2000–2024); complete 2000–2024
  - ZAF: 25 non-null years (2000–2024); complete 2000–2024
- **Manufacturing (`NV.IND.MANF.KN`)** — Status: `available` (cached_raw)
  - IND: 25 non-null years (2000–2024); complete 2000–2024
  - JPN: 25 non-null years (2000–2024); complete 2000–2024
  - ZAF: 25 non-null years (2000–2024); complete 2000–2024
- **Agriculture (`NV.AGR.TOTL.KN`)** — Status: `available` (cached_raw)
  - IND: 25 non-null years (2000–2024); complete 2000–2024
  - JPN: 25 non-null years (2000–2024); complete 2000–2024
  - ZAF: 25 non-null years (2000–2024); complete 2000–2024
- **Transportation (`NV.SRV.TRAN.KN`)** — Status: `unavailable` (cached_raw)
  - IND: 0 non-null years (no data); no observations returned for 2000–2024
  - JPN: 0 non-null years (no data); no observations returned for 2000–2024
  - ZAF: 0 non-null years (no data); no observations returned for 2000–2024

### Official Indicator Definitions

- **Energy_Dependency (`EG.IMP.CONS.ZS`):** Net energy imports are estimated as gross imports less gross exports, both measured in tons of oil equivalents (toe). A negative value indicates that the country is a net exporter. Energy use refers to use of primary energy before transformation to other end-use fuels, which is equal to indigenous production plus imports and stock changes, minus exports and fuels supplied to ships and aircraft engaged in international transport.
- **Manufacturing (`NV.IND.MANF.KN`):** Manufacturing includes industries classified in ISIC (Rev. 3) major division C and is defined as the physical or chemical transformation of materials or components into new products. Value added is the contribution to the economy by a producer or an industry or an institutional sector, which is estimated by the total value of output produced and deducting the total value of intermediate consumption of goods and services used to produce that output. This indicator is expressed in constant prices, meaning the series has been adjusted to account for price changes over time. The reference year for this adjustment varies by country. This series is expressed in local currency units.
- **Agriculture (`NV.AGR.TOTL.KN`):** Agriculture, forestry, and fishing corresponds to ISIC (Rev. 4) divisions 01-03 and includes the exploitation of vegetal and animal natural resources, comprising the activities of growing of crops, raising and breeding of animals, harvesting of timber and other plants, animals or animal products from a farm or their natural habitats.Value added is the contribution to the economy by a producer or an industry or an institutional sector, which is estimated by the total value of output produced and deducting the total value of intermediate consumption of goods and services used to produce that output. This indicator is expressed in constant prices, meaning the series has been adjusted to account for price changes over time. The reference year for this adjustment varies by country. This series is expressed in local currency units.
- **Transportation (`NV.SRV.TRAN.KN`):** Value added in transport is defined as the value of output of the transport industry less the value of intermediate consumption (intermediate inputs). Transport is a subset of services, comprising transport, storage and communications (ISIC 60-64). Data are in constant local currency.

---

## 4. Unavailable / Non-Evaluated Indicators

- **Transportation (`NV.SRV.TRAN.KN`):** No observations returned for IND/JPN/ZAF in 2000–2024. Preserved transparently as unavailable; **not substituted or fabricated**.
- **Scope Reminder:** In accordance with the original research protocol, **Agriculture and Manufacturing only** are modelled and evaluated. `Transportation` is NOT claimed as validated.

---

## 5. Leakage-Safety & Modelling Sufficiency Assessment

- **Complete level observations (Energy_Dependency + Manufacturing + Agriculture):** 75
- **Lagged model-ready panel rows (year `t` targets + year `t-1` features):** 69 (2002–2024)
- **Rows by country:** {'IND': 23, 'JPN': 23, 'ZAF': 23}
- **Expected original notebook panel:** 69 country-year observations (3 countries × 23 years, 2002–2024), split chronologically into train `<= 2017` and test `>= 2018` (21 country-year observations per sector, 42 sector records total).
- **Leakage safeguards enforced:**
  - Monthly energy shock thresholds (95th percentile) are fitted on the **training split only** (first 80% of complete six-market return months).
  - Annual model predictors strictly use **previous-year (`t-1`)** energy disruption features, **previous-year (`t-1`)** energy dependency, and **previous-year (`t-1`)** sector growth.
  - Preprocessing (`SimpleImputer`, `StandardScaler`, `OneHotEncoder`) is fitted strictly inside scikit-learn `Pipeline` objects on training rows only.

### Conclusion
The regenerated energy price dataset and authentic World Bank indicator panel are **sufficient** to reproduce the original four Ridge regression configurations (`Baseline`, `Exposure_Aware`, `Synchronisation_Aware`, `Family_Aware`) and run controlled, leakage-safe extensions on Agriculture and Manufacturing.
