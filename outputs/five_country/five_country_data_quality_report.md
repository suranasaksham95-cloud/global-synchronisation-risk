# GSR v2 — Five-Country Data Quality & Expansion Report

**Generated:** 2026-12-27 10:22 UTC
**Countries Requested:** IND (India), JPN (Japan), ZAF (South Africa), CHN (China), USA (United States)
**Original 3-Country Experiment Preserved:** YES (separate version under `GSR_Data/processed/` and `outputs/evidence_exports/`)
**Five-Country Panel Status:** PARTIAL — see coverage below
**Model-Ready Panel Rows:** 92 (2002–2024)
**Rows by Country:** `{'IND': 23, 'JPN': 23, 'USA': 23, 'ZAF': 23}`

## 1. World Bank Indicator Coverage (2000–2024)

| Indicator | Code | Status | Non-Null Obs | Observed Years | Role |
|---|---|---|---:|---|---|
| Energy_Dependency | `EG.IMP.CONS.ZS` | **available** | 125/125 | 2000–2024 | Core exposure predictor (required) |
| Manufacturing | `NV.IND.MANF.KN` | **available** | 100/125 | 2000–2024 | Core sector target (required) |
| Agriculture | `NV.AGR.TOTL.KN` | **available** | 125/125 | 2000–2024 | Core sector target (required) |
| GDP_Growth | `NY.GDP.MKTP.KD.ZG` | **available** | 125/125 | 2000–2024 | Macroeconomic context indicator |
| CPI_Inflation | `FP.CPI.TOTL.ZG` | **available** | 125/125 | 2000–2024 | Macroeconomic context indicator |
| Energy_Use_Per_Capita | `EG.USE.PCAP.KG.OE` | **available** | 125/125 | 2000–2024 | Supplementary exposure context indicator |
| Transportation | `NV.SRV.TRAN.KN` | **unavailable** | 0/125 | None | Availability check only (NOT validated in original models) |

## 2. Core Indicator Coverage by Country

### Energy_Dependency (`EG.IMP.CONS.ZS`)
- **IND (India):** 25 yrs (2000–2024) — complete
- **JPN (Japan):** 25 yrs (2000–2024) — complete
- **ZAF (South Africa):** 25 yrs (2000–2024) — complete
- **CHN (China):** 25 yrs (2000–2024) — complete
- **USA (United States):** 25 yrs (2000–2024) — complete

### Manufacturing (`NV.IND.MANF.KN`)
- **IND (India):** 25 yrs (2000–2024) — complete
- **JPN (Japan):** 25 yrs (2000–2024) — complete
- **ZAF (South Africa):** 25 yrs (2000–2024) — complete
- **CHN (China):** 0 yrs (no data) — missing: [2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
- **USA (United States):** 25 yrs (2000–2024) — complete

### Agriculture (`NV.AGR.TOTL.KN`)
- **IND (India):** 25 yrs (2000–2024) — complete
- **JPN (Japan):** 25 yrs (2000–2024) — complete
- **ZAF (South Africa):** 25 yrs (2000–2024) — complete
- **CHN (China):** 25 yrs (2000–2024) — complete
- **USA (United States):** 25 yrs (2000–2024) — complete

### GDP_Growth (`NY.GDP.MKTP.KD.ZG`)
- **IND (India):** 25 yrs (2000–2024) — complete
- **JPN (Japan):** 25 yrs (2000–2024) — complete
- **ZAF (South Africa):** 25 yrs (2000–2024) — complete
- **CHN (China):** 25 yrs (2000–2024) — complete
- **USA (United States):** 25 yrs (2000–2024) — complete

### CPI_Inflation (`FP.CPI.TOTL.ZG`)
- **IND (India):** 25 yrs (2000–2024) — complete
- **JPN (Japan):** 25 yrs (2000–2024) — complete
- **ZAF (South Africa):** 25 yrs (2000–2024) — complete
- **CHN (China):** 25 yrs (2000–2024) — complete
- **USA (United States):** 25 yrs (2000–2024) — complete

### Transportation (`NV.SRV.TRAN.KN`)
- **IND (India):** 0 yrs (no data) — complete
- **JPN (Japan):** 0 yrs (no data) — complete
- **ZAF (South Africa):** 0 yrs (no data) — complete
- **CHN (China):** 0 yrs (no data) — complete
- **USA (United States):** 0 yrs (no data) — complete

## 3. Separate v2 Five-Country Holdout Results (2018–2024)

| Model | Countries Evaluated | Test Records | MAE | RMSE | Mean Error | R² |
|---|---|---:|---:|---:|---:|---:|
| `Baseline` | IND, JPN, USA, ZAF | 56 | 3.94904 | 5.25954 | -0.96988 | 0.0410 |
| `Exposure_Aware` | IND, JPN, USA, ZAF | 56 | 4.09922 | 5.41782 | -1.15616 | -0.0176 |
| `Synchronisation_Aware` | IND, JPN, USA, ZAF | 56 | 4.93501 | 6.20562 | -0.32325 | -0.3351 |
| `Family_Aware` | IND, JPN, USA, ZAF | 56 | 4.06532 | 5.42111 | -0.54664 | -0.0189 |

## 4. Source URLs

- **Energy_Dependency (`EG.IMP.CONS.ZS`):** https://api.worldbank.org/v2/country/IND;JPN;ZAF;CHN;USA/indicator/EG.IMP.CONS.ZS?date=2000:2024&format=json&per_page=2000
- **Manufacturing (`NV.IND.MANF.KN`):** https://api.worldbank.org/v2/country/IND;JPN;ZAF;CHN;USA/indicator/NV.IND.MANF.KN?date=2000:2024&format=json&per_page=2000
- **Agriculture (`NV.AGR.TOTL.KN`):** https://api.worldbank.org/v2/country/IND;JPN;ZAF;CHN;USA/indicator/NV.AGR.TOTL.KN?date=2000:2024&format=json&per_page=2000
- **GDP_Growth (`NY.GDP.MKTP.KD.ZG`):** https://api.worldbank.org/v2/country/IND;JPN;ZAF;CHN;USA/indicator/NY.GDP.MKTP.KD.ZG?date=2000:2024&format=json&per_page=2000
- **CPI_Inflation (`FP.CPI.TOTL.ZG`):** https://api.worldbank.org/v2/country/IND;JPN;ZAF;CHN;USA/indicator/FP.CPI.TOTL.ZG?date=2000:2024&format=json&per_page=2000
- **Energy_Use_Per_Capita (`EG.USE.PCAP.KG.OE`):** https://api.worldbank.org/v2/country/IND;JPN;ZAF;CHN;USA/indicator/EG.USE.PCAP.KG.OE?date=2000:2024&format=json&per_page=2000
- **Transportation (`NV.SRV.TRAN.KN`):** https://api.worldbank.org/v2/country/IND;JPN;ZAF;CHN;USA/indicator/NV.SRV.TRAN.KN?date=2000:2024&format=json&per_page=2000
