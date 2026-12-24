# DOE versus MERRA-2 CNN-HAQAST: single-cell exploratory comparison

I compared all eight DOE station records (seven valley sites and nearby Dhulikhel) with the **existing** Giovanni hourly series in this repository. This is a temporal agreement experiment with a shared model cell, not independently collocated multi-station validation. The file metadata identify 27.5° N, 85.625° E and all quality levels; QFLAG is absent. I have not applied the earlier Embassy correction to other stations.

## Reproduction

From the repository root (after building the DOE input using research/README.md):

```bash
python research/merra_exploratory.py --ground research/results/daily_private.csv --hourly g4.areaAvgTimeSeries.MERRA2_CNN_HAQAST_PM25_1_MERRA2_CNN_Surface_PM25.20170301-20260618.85E_27N_85E_27N.csv --out research/merra_results
cd research
python -m unittest -v test_merra_exploratory
jupyter notebook DOE_MERRA_exploratory.ipynb
```

Dependencies are covered by research/requirements.txt. The exact hourly Git blob is a2e511c359219222d68ba48a5ab20a9bc5405613 (verified locally); the retrieved data contain 58,590 valid hourly observations and one malformed final timestamp. Valid values run 2017-03-01 00:30 UTC to 2023-11-06 05:30 UTC. Although the filename says 2026, no later values are present. I shifted hourly midpoint times to Asia/Kathmandu before daily aggregation, used at least 18 valid hours, and checked the 2,441 resulting daily means against repository daily output (maximum absolute difference zero). Full-day sensitivity uses exactly 24 hours. I assume DOE dates represent local days pending confirmation of averaging convention; fractional hour boundary weighting is not attempted.

## Statistical approach

- Pair each station and model on identical source calendar dates; neither series is filled. Primary analysis includes provisional 2016–2020 DOE extraction, and separate sensitivity uses independently audited 2021–2025 records (with actual MERRA overlap ending in 2023).
- Daily metrics: Pearson r, Spearman rho, ground-on-model OLS with intercept, in-sample R² = r², raw predictive R² = 1 − SSE/SST, model-minus-ground bias, RMSE and MAE (µg/m³).
- 95% exploratory percentile intervals for r, OLS slope and bias via 1,999 joint resamples of occupied nonoverlapping 30-day calendar blocks, with 14-day sensitivity. Blocks preserve within-block dependence but do not fully remove nonstationarity/seasonality or dependence across blocks; no naive iid p-values or multiple-testing claims.
- Monthly comparisons use averages of the same daily pairs, requiring at least 75% of the calendar month's days. Calendar-month anomalies subtract station/model paired-sample month-of-year means separately, then recompute r; this is descriptive, not held-out and not causal.
- Outlier sensitivity excludes flagged ground values ≤1 or >500 µg/m³; no such exclusions in main analysis. Chronological linear calibration trains on pre-2023 pairs only, and tests from 2023 onward on common dates against raw model and training-mean baseline (minimum 60 each). Nonnegative calibrated predictions; do not apply correction to full observed record. No gap reconstruction.
- Scatter plots use model as x, DOE as y, common equal axes in multi-panel figures, grey 1:1 and orange ordinary least squares line over observed model x range. Single-station plots have station-specific equal limits.

## Interpretation

Khumaltar and Kirtipur have high temporal correlations, but station-specific coverage differs and all stations use the same modeled cell. Monthly correlations benefit from aggregation and seasonal cycle. Removing paired-sample month-of-year means substantially weakens correlations; this highlights that raw correlation can overstate short-term skill. The chronological results do not support universally improved calibration: Bhaisepati, Khumaltar and Shankhapark have worse test RMSE after correction, while Pulchowk and Ratnapark improve, and Kirtipur changes minimally. These results use the same all-quality shared-cell model series, not a quality-filtered station-specific product. Dhulikhel remains a comparison site, not a valley station.

I would not interpret OLS slope or correlation as causal or use these metrics alone to select a gap-fill algorithm. Actual station-specific grid values with QFLAG 3–4, verified ground aggregation, and an independently audited legacy DOE workbook are still required for formal multi-site validation.

NASA product documentation: https://docserver.gesdisc.eosdis.nasa.gov/public/project/HAQAST/Pawan_Gupta/README_MERRA2_CNN_HAQAST_PM25_V1.pdf

AI assisted implementation and figures; I will review before merging.
