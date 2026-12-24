# DOE station research extension

I extended my original Embassy/Phora Durbar analysis with daily Department of Environment observations for seven Kathmandu Valley stations and Dhulikhel, a nearby comparator. I kept the earlier work unchanged. This extension is descriptive and exploratory, not a causal or regulatory compliance study.

## Reproduce

From the repo root, install the separate environment:
```bash
pip install -r research/requirements.txt
python research/analyze.py --inputs /path/to/DOE-workbooks --legacy data/doe_kathmandu_valley_pm25_daily_2016_2025.csv --out research/results
cd research
python -m unittest -v test_analysis
jupyter notebook DOE_station_analysis.ipynb
```

The 2021–2025 workbooks were independently parsed. The older 2016–2020 workbook transfer was unconfirmed, so I reused only its previously extracted records. The combined period is provisional. The audit extracted 6,562 station-days from the five workbooks and retained 6,561 historical rows, totaling 13,123. The original daily input is not newly redistributed here. Source file hashes and per-sheet counts are in provenance.csv. If the old workbook becomes available, an independently verified parser for its PM2.5 blocks is required before the full decade is verified. The current parser intentionally does not silently parse that layout.

## Decisions and evidence

- Dates are source dates, assumed local calendar days; confirm original averaging convention with DOE. No hourly observations are available for DOE diurnal analysis. Negative/nonfinite measures and conflicting duplicates would be missing; documented zeros and high values are retained in primary analysis. Values ≤1 or >500 are flagged for sensitivity rather than assumed instrument faults. Daily and flagged-record files are private outputs.
- Calendar-day coverage includes leap days and all years, even years where a station was absent. Annual and monthly means require ≥75% coverage for comparisons; annual sensitivity uses 60%, 75%, 90%. Missing days remain missing, never zero. The monthly and annual tables include incomplete means only for auditing. Seasonal table pools eligible monthly means with each month equally weighted; station-specific year coverage differs.
- I report observed-day fractions strictly above WHO 2021 daily PM2.5 guideline 15 and Nepal 2012 24-hour benchmark 40 µg/m³. These fractions are not formal compliance determinations. WHO annual guideline is 5 µg/m³; annual means in the table can be compared with it, with coverage caveats.
- Same-date Pearson/Spearman and paired differences use each station pair's overlapping records; 999 resamples of calendar blocks (30 days, 14-day sensitivity); minimum eight observed blocks for CIs. Intervals are exploratory and assume comparable blocks; seasonality and irregular availability can bias estimates.
- Mann–Kendall-equivalent Kendall tau versus year and Sen slopes are calculated only when ≥4 eligible annual means exist. Unadjusted p-values and slope intervals assume independent years and are not confirmatory, particularly with missing years; I do not claim significant district-wide trends.
- Official DOE 2024 report Table 1 identifies seven station sites and coordinates. The 2021 report confirms TU monitor is near DHM weather station, supporting Kirtipur mapping, though instrument continuity remains unverified. Dhulikhel has conflicting coordinates in DOE 2021 annexes, so it is not collocated pending confirmation.

## What I found

The audited 2021–2025 Ratnapark record has 1,457 valid days, mean 45.88 µg/m³, and 50.72% of observed days exceed 40 µg/m³. For Khumaltar the corresponding 1,293 days average 41.80 µg/m³; 49.11% exceed 40. The sites represent different observed dates, so their pooled means are not a fair spatial ranking. On 1,042 common dates Khumaltar and Ratnapark have Pearson r≈0.92. Khumaltar minus Ratnapark averages −1.91 µg/m³ (30-day block interval −4.96 to 1.36). I interpret this as shared variation, not proof of identical sources.

Across the provisional decade, eligible monthly means are much lower in monsoon than winter at each of the seven valley stations. This is compatible with wet scavenging and seasonal ventilation, but I have not isolated meteorological drivers or emission changes. At 75% coverage only Bhaisepati and Ratnapark have at least four qualifying annual means; their exploratory Sen slopes are +4.45 and +0.54 µg/m³/year with wide intervals spanning zero. No defensible monotonic trend conclusion follows.

## NASA CNN-HAQAST follow-up (blocked for real data)

NASA V1 is a CNN-adjusted **model-estimated** surface PM2.5 product, not a direct satellite observation. The official documentation describes 0.5° × 0.625°, hourly centered times, QFLAG 3–4 recommended. The existing Giovanni file header gives cell center (27.5 N, 85.625 E) and all quality levels. Official station coordinates span two nominal nearest cells; shared model cells are not independent spatial validations. The original result remains historical, but I will not use it as a quality-filtered multi-station validation. NASA catalog currently describes coverage through 2024; verify actual granules before claiming 2025.

I prepared a separate script and notebook using real NetCDFs with concentration and QFLAG. Download the Nepal subset with temporal padding from NASA GES DISC/Earthdata; preserve coordinate names, timestamps, units and quality flags. Put NetCDFs in a private directory. After confirming the DOE daily convention, run:

```bash
python research/nasa_validation.py --nc-dir /path/to/nc --ground research/results/daily_private.csv --out research/nasa_results --confirm-local-day
```

The code selects nearest native grid point, rejects low QFLAG, converts UTC midpoint timestamps to Asia/Kathmandu and requires ≥18 valid hours. Daily midpoint allocation rather than exact fractional interval weighting is an explicit approximation. It fits station-specific linear correction only before 2023, tests from 2023 onward on identical held-out dates against raw and train-mean baselines, and keeps post-cutoff reconstruction separate from measurements. No real NASA validation/calibration results or gap estimates were computed; tests of calibration are synthetic only. The raw NetCDF reader requires xarray and remains untested on actual files. Before publication I would also compare monthly paired metrics, alternate temporal aggregation/grid selection, residual autocorrelation, meteorological covariates and spatial holdout if possible and confirm whether monitoring data were included in CNN training.

## Sources (accessed 2026-12-24)

- DOE 2024 report, Table 1: https://doenv.gov.np/progressfiles/AQMS-Report-2024-1767241449.pdf
- DOE 2021 report, section 2.11 and GPS annexes: https://www.doenv.gov.np/progressfiles/Final-Report_AQMS_2021-1695546623-1714923610.pdf
- DOE 2023 report, national standard: https://doenv.gov.np/progressfiles/AQMS-Report-2023-1766562169.pdf
- WHO (2021), guideline table: https://www.ncbi.nlm.nih.gov/books/NBK574582/table/fm-ch1.tab1/
- NASA product: https://data.nasa.gov/dataset/merra2-cnn-haqast-bias-corrected-global-hourly-surface-total-pm2-5-mass-concentration-v1-m
- NASA product guide: https://docserver.gesdisc.eosdis.nasa.gov/public/project/HAQAST/Pawan_Gupta/README_MERRA2_CNN_HAQAST_PM25_V1.pdf

AI assisted with code, analysis and documentation; I will review the results and confirm station metadata and data redistribution permission before merging.
