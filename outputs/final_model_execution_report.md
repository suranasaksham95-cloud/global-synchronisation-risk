# GSR Intelligence — Final Model Execution Report

**Execution Timestamp:** 2026-12-27 09:11 UTC
**Energy Dataset Version:** `energy_prices_clean.csv` — 803 rows × 72 cols (1960-01-01 to 2026-11-01)
**Economic Dataset Version:** World Bank WDI API (`IND`, `JPN`, `ZAF`, 2000–2024); `EG.IMP.CONS.ZS`, `NV.IND.MANF.KN`, `NV.AGR.TOTL.KN` complete (75/75 each); `NV.SRV.TRAN.KN` unavailable (0/75).

## Execution Status Checklist

- **Actual Prediction Model Working:** YES — 14 sklearn `Ridge(alpha=1.0)` pipelines fitted & persisted (2 sectors × [4 original + 3 extension models]) for both `holdout_2002_2017` and `full_2002_2024` registries under `outputs/models/`.
- **Supported Country-Sector Combinations (6/6):** `IND`/`JPN`/`ZAF` × `Agriculture`/`Manufacturing`.
- **Unsupported Sector:** `Transportation` (`NV.SRV.TRAN.KN`) — 0 observations returned by World Bank API; excluded honestly.
- **Original Experiments Reproduced:** YES — all 4 models match saved evidence CSVs within `≤ 5e-6` rounding.
- **Future / Scenario Mode Supported:** YES — (a) **Observed-2024 → 2025 out-of-sample estimate** (all 2024 features authentically observed; no actual 2025 target claimed), and (b) **Custom Stress Scenario** with explicit user assumptions.
- **Limitations Preserved:** Small economic panel (n=69); non-causal correlations; uncalibrated empirical residual bands (not 80% calibrated CIs); Baseline outperforms advanced synchronisation models overall.

## Sample Observed-2024 → 2025 Out-of-Sample Estimates (Baseline, Trained 2002–2024)

| Country | Sector | Estimated 2025 Growth (%) | Uncalibrated P10–P90 Band | Actual 2025 |
|---|---|---:|---|---|
| IND | Agriculture | 3.322% | [-4.24%, 9.83%] | Not yet available |
| JPN | Agriculture | -1.714% | [-9.28%, 4.80%] | Not yet available |
| ZAF | Agriculture | 4.392% | [-3.17%, 10.90%] | Not yet available |
| IND | Manufacturing | 6.353% | [0.62%, 10.85%] | Not yet available |
| JPN | Manufacturing | 2.315% | [-3.42%, 6.81%] | Not yet available |
| ZAF | Manufacturing | 1.302% | [-4.43%, 5.80%] | Not yet available |

## Generated Evidence Files

- Exported CSV tables: `C:\Users\Saksham\Downloads\GSR_Antigravity_Starter_Package_UPDATED\GSR_Antigravity_Starter_Package\outputs\evidence_exports`
- Persisted trained models: `C:\Users\Saksham\Downloads\GSR_Antigravity_Starter_Package_UPDATED\GSR_Antigravity_Starter_Package\outputs\models`
- Static charts (5 PNGs): `C:\Users\Saksham\Downloads\GSR_Antigravity_Starter_Package_UPDATED\GSR_Antigravity_Starter_Package\outputs\charts`
- Documentation: `outputs/data_preparation_report.md`, `outputs/feature_documentation.md`, `outputs/model_evaluation_report.md`, `outputs/final_model_execution_report.md`
