# GSR Intelligence — Model Evaluation Report

**Generated:** 2026-12-27 09:11 UTC
**Model Family:** `Ridge(alpha=1.0)` inside scikit-learn `Pipeline` (`SimpleImputer(median)` + `StandardScaler` for numerics; `SimpleImputer(most_frequent)` + `OneHotEncoder(handle_unknown='ignore')` for `Country`).
**Dataset Panel:** 69 country-year observations (`IND`, `JPN`, `ZAF`, 2002–2024); 48 training rows (`2002–2017`) and 21 test rows (`2018–2024`) per sector (42 total test records).

## 1. Original Four Models vs Saved Experimental Evidence (2018–2024 Holdout)

| Model | Recomputed MAE | Saved MAE | Diff | Recomputed RMSE | Saved RMSE | Mean Error | R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Baseline` | 4.151907 | 4.15191 | -0.000003 | 5.624004 | 5.62400 | -1.36868 | 0.0105 |
| `Exposure_Aware` | 4.162931 | 4.16293 | +0.000001 | 5.582701 | 5.58270 | -1.40930 | 0.0250 |
| `Synchronisation_Aware` | 4.739366 | 4.73937 | -0.000004 | 6.184388 | 6.18439 | -0.56626 | -0.1965 |
| `Family_Aware` | 4.981520 | 4.98152 | +0.000000 | 6.740589 | 6.74059 | -2.85940 | -0.4214 |

## 2. Sector-Level Holdout Performance (n = 21 per sector)

| Sector | Model | MAE | Saved MAE | RMSE | R² |
|---|---|---:|---:|---:|---:|
| Agriculture | `Baseline` | 4.17312 | 4.17312 | 5.71242 | 0.0528 |
| Agriculture | `Exposure_Aware` | 4.16860 | 4.16860 | 5.69818 | 0.0575 |
| Agriculture | `Synchronisation_Aware` | 4.14418 | 4.14418 | 5.65719 | 0.0710 |
| Agriculture | `Family_Aware` | 6.10378 | 6.10378 | 7.84658 | -0.7872 |
| Manufacturing | `Baseline` | 4.13069 | 4.13069 | 5.53418 | -0.0393 |
| Manufacturing | `Exposure_Aware` | 4.15727 | 4.15727 | 5.46479 | -0.0134 |
| Manufacturing | `Synchronisation_Aware` | 5.33455 | 5.33455 | 6.67005 | -0.5098 |
| Manufacturing | `Family_Aware` | 3.85926 | 3.85926 | 5.41316 | 0.0056 |

## 3. Does Synchronisation Add Predictive Value? (Paired Differences, n = 42)

| Comparison (Positive = Candidate Improves MAE) | Mean ΔMAE | Median ΔMAE | Wins | Losses | Win Rate % |
|---|---:|---:|---:|---:|---:|
| `Baseline_vs_Exposure_Aware` | -0.0110 | -0.0568 | 19 | 23 | 45.24% |
| `Baseline_vs_Synchronisation_Aware` | -0.5875 | -0.3802 | 16 | 26 | 38.10% |
| `Baseline_vs_Family_Aware` | -0.8296 | -0.3262 | 19 | 23 | 45.24% |
| `Exposure_Aware_vs_Synchronisation_Aware` | -0.5764 | -0.0052 | 20 | 22 | 47.62% |
| `Exposure_Aware_vs_Family_Aware` | -0.8186 | -0.3416 | 19 | 23 | 45.24% |

**Honest Empirical Conclusion:** On the overall 2018–2024 holdout, **Baseline** achieves the lowest MAE (`4.152 pp`). Neither `Exposure_Aware` (`4.163`), `Synchronisation_Aware` (`4.739`), nor `Family_Aware` (`4.982`) beat `Baseline` overall. Sector-level patterns are mixed (`Synchronisation_Aware` slightly improves Agriculture MAE but worsens Manufacturing; `Family_Aware` lowers Manufacturing MAE but sharply worsens Agriculture).

## 4. Controlled Extensions (2018–2024 Holdout, Separate Track)

| Model | MAE | RMSE | Mean Error | R² | Empirical P10–P90 Hit Rate (Uncalibrated) |
|---|---:|---:|---:|---:|---:|
| `Ext_Volatility_Aware` | 4.2834 | 5.6074 | -0.5803 | 0.0163 | 69.0% |
| `Ext_Persistence_Aware` | 5.0239 | 6.4895 | -2.4489 | -0.3175 | 64.3% |
| `Ext_Cooccurrence_4Bucket` | 4.8796 | 6.2872 | -0.6773 | -0.2367 | 61.9% |

## 5. Chronological Backtesting Summary

### Expanding-Window Backtest (2013–2024, n = 72 per model)

| Model | MAE | RMSE | Mean Error |
|---|---:|---:|---:|
| `Baseline` | 4.0021 | 5.3723 | -0.7875 |
| `Exposure_Aware` | 4.2217 | 5.5470 | -1.2789 |
| `Synchronisation_Aware` | 4.3021 | 5.6720 | -0.8433 |
| `Ext_Volatility_Aware` | 4.3404 | 5.6852 | -0.8189 |
| `Ext_Cooccurrence_4Bucket` | 4.4065 | 5.8133 | -0.9178 |
| `Family_Aware` | 4.4778 | 5.9819 | -1.8052 |
| `Ext_Persistence_Aware` | 4.7770 | 6.0368 | -1.0500 |

### Rolling 10-Year Window Backtest (2012–2024, n = 78 per model)

| Model | MAE | RMSE | Mean Error |
|---|---:|---:|---:|
| `Baseline` | 3.9800 | 5.4722 | -0.5627 |
| `Synchronisation_Aware` | 4.8129 | 6.3562 | -2.0784 |
| `Ext_Volatility_Aware` | 4.8792 | 6.2645 | -1.6979 |
| `Ext_Cooccurrence_4Bucket` | 4.9147 | 6.4624 | -2.0691 |
| `Exposure_Aware` | 4.9716 | 6.5167 | -2.1714 |
| `Family_Aware` | 4.9809 | 6.6044 | -2.3853 |
| `Ext_Persistence_Aware` | 6.1177 | 7.6788 | -1.5626 |