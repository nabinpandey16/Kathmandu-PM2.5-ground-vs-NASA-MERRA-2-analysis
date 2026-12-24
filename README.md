# Kathmandu Valley $\text{PM}_{2.5}$ Ground vs. NASA MERRA-2 Analysis (2017–2026)

This repository contains my air quality data cleaning, trend analysis, satellite validation, and linear bias-calibration work for the Kathmandu Valley using U.S. diplomatic ground station records and NASA MERRA-2 CNN-HAQAST surface $\text{PM}_{2.5}$ estimates.

Everything is organized in one self-contained Jupyter notebook: [`Kathmandu_PM25_Complete_Analysis.ipynb`](Kathmandu_PM25_Complete_Analysis.ipynb).

---

## What I Did

1. **Hourly Ground Station QC (`2017–2021`):** Cleaned OpenAQ hourly records for **Embassy Maharajgunj** (`3459`) and **Phora Durbar** (`3460`) by removing `-999` missing flags and `>= 980` (`985.0`) BAM-1020 ceiling glitches, then analyzed the diurnal and monthly cycles.
2. **Daily AQI Conversion (`2017–2026`):** Converted daily **AQICN** index values into $\text{PM}_{2.5}$ concentration ($\mu\text{g/m}^3$) using the inverse 2024 US EPA piecewise linear breakpoint equation and counted AQI health-category days per year.
3. **Satellite Alignment (`UTC` $\rightarrow$ `UTC+05:45`):** Parsed the NASA Giovanni `MERRA2_CNN_HAQAST_PM25` hourly time series (`2017-03-01` to `2023-11-06`), shifted timestamps to Nepal Standard Time (`Asia/Kathmandu`), and removed `-999` fill values.
4. **Daily & Monthly Validation:** Evaluated NASA MERRA-2 against all three ground references using $R$, $R^2$, $p$-value, $\text{RMSE}$, and Mean Bias.
5. **Linear Bias Calibration & Gap-Filling:** Fitted $\widehat{\text{PM}}_{2.5,\text{Embassy}} = 0.648 \cdot \text{MERRA2} + 10.82$ to remove the regional grid offset and reconstruct `1,118` missing Embassy days through November 2023.

---

## Key Validation Results

| Ground Reference | Scale | $n$ | $R$ | $R^2$ | $\text{RMSE}$ ($\mu\text{g/m}^3$) | Bias ($\mu\text{g/m}^3$) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| Embassy Maharajgunj | Daily | 1324 | 0.747 | 0.558 | 26.7 | +7.8 |
| Phora Durbar | Daily | 1351 | 0.793 | 0.629 | 24.4 | +0.2 |
| AQICN Daily Est. | Daily | 2263 | 0.736 | 0.541 | 27.1 | +13.2 |
| Embassy Maharajgunj | Monthly | 49 | 0.905 | 0.818 | 16.5 | +7.8 |
| Phora Durbar | Monthly | 49 | 0.927 | 0.859 | 12.5 | -0.2 |
| AQICN Daily Est. | Monthly | 81 | 0.868 | 0.754 | 20.1 | +13.0 |

After linear calibration against Embassy Maharajgunj, daily $\text{RMSE}$ drops from `26.7` to `21.8 µg/m³` and bias drops from `+7.8` to `0.0 µg/m³`.

---

## Repository Files

- `Kathmandu_PM25_Complete_Analysis.ipynb` — Complete notebook with all formulas, code, outputs, and annotated figures.
- Raw inputs:
  - `us-embassy, kathmandu-air-quality.csv` (AQICN daily AQI, 2017–2026)
  - `tmpv4ryiymi.csv` (OpenAQ Embassy Kathmandu hourly, 2017–2021)
  - `tmpaoakgen9.csv` (OpenAQ Phora Durbar hourly, 2017–2021)
  - `g4.areaAvgTimeSeries.MERRA2_CNN_HAQAST_PM25_1_MERRA2_CNN_Surface_PM25.20170301-20260618.85E_27N_85E_27N.csv` (NASA Giovanni MERRA-2 CNN hourly)
- Processed outputs & figures:
  - `kathmandu_hourly_clean.csv`, `kathmandu_daily_aqi_clean.csv`, `kathmandu_2017_2026_unified.csv`, `kathmandu_ground_vs_merra2.csv`, `kathmandu_calibrated_final.csv`
  - `kathmandu_pm25_trends.png`, `kathmandu_merra2_validation.png`, `kathmandu_final_calibrated_series.png`, `manuscript_figures.png`

---

## How to Run

```bash
pip install -r requirements.txt
jupyter notebook Kathmandu_PM25_Complete_Analysis.ipynb
```

---

## DOE station extension (2016–2025)

I added [`DOE_Kathmandu_Valley_PM25_Analysis.ipynb`](DOE_Kathmandu_Valley_PM25_Analysis.ipynb), a separate, reproducible notebook for Department of Environment (DOE) daily PM2.5 measurements. It preserves my original Embassy/Phora Durbar versus NASA comparison and does **not** apply that Embassy calibration to other sites.

The cleaned observational file is [`data/doe_kathmandu_valley_pm25_daily_2016_2025.csv`](data/doe_kathmandu_valley_pm25_daily_2016_2025.csv): **13,123 station-days from eight stations**, 2016–2025, with original source-period and worksheet provenance. I included Ratnapark, Bhaisepati, Bhaktapur, Pulchowk, Shankhapark, Khumaltar, Kirtipur (the 2021 TU sheet is treated as a possible Kirtipur-area continuation; verify exact site before longitudinal inference), and **Dhulikhel as a nearby comparison station, not a Kathmandu Valley station**. The older DOE workbooks have different layouts; the 2016–2020 extraction uses only PM2.5-labeled blocks.

The notebook creates five PNG plots in `figures/`: observation coverage, raw daily records, monthly seasonal pattern, annual means subject to a **75% observed-day threshold**, and paired-date differences relative to Ratnapark. It also exports `data/doe_valley_annual_summary.csv` and `data/doe_valley_same_day_comparison.csv`. These plots are descriptive; missing days are not zero or interpolated, and differences are not causal estimates.

**Run:** `pip install -r requirements.txt` then `jupyter notebook DOE_Kathmandu_Valley_PM25_Analysis.ipynb`, and run all cells from the repository root. To run the notebook with pandas Excel source processing separately, install `openpyxl` as needed; the notebook itself reads the cleaned CSV. See `data/source_inventory.csv` for the supplied DOE workbook provenance. For model validation beyond the earlier single-location Giovanni extraction, I would need station-specific MERRA-2 CNN-HAQAST grid estimates and quality flags; the DOE extension does **not** claim new NASA validation results.


---

## Expanded DOE multi-station research audit (December 2026)

I have extended the initial DOE notebook with a separate, more systematic [`research/` workflow](research/README.md), while preserving the original Embassy/Phora Durbar analysis and the initial extension. The new analysis independently rebuilds 2021–2025 observations from five original workbooks (6,562 station-days); the older 2016–2020 records (6,561 station-days) remain provisional because the original workbook transfer could not be verified. The combined count is 13,123. My new workflow includes calendar coverage, QC sensitivity, monthly/seasonal/annual summaries, exploratory Mann–Kendall/Sen slopes, threshold frequencies, and same-day station correlations and block-bootstrap differences. I used official station coordinates and kept Dhulikhel separate from the valley sites.

I have prepared a separate NASA CNN-HAQAST notebook and quality-filtered collocation and chronological holdout calibration code. The original Giovanni series represents one cell and all quality levels; it cannot support a new station-specific quality-filtered validation. I have not calculated or claimed new NASA accuracy or gap estimates without real QFLAG-containing NetCDFs and confirmed daily timestamps.

See the [research README](research/README.md), [ground notebook](research/DOE_station_analysis.ipynb), [NASA notebook](research/NASA_station_validation.ipynb), and [aggregate outputs](research/results/). The full local bundle contains seven PNG/PDF figures, private day-level outputs, provenance and audit logs. I ran the ground script and five unit tests, checked 16 numerical claims, and executed notebook code cells as Python (not a Jupyter kernel). Raw DOE workbooks and newly parsed daily-level records are not newly posted here. AI assisted with the implementation and documentation. I will verify the original older workbook, metadata, data rights and actual NASA inputs before merging this draft.


### Exploratory all-station comparison using existing Giovanni series

I independently aggregated the actual repository hourly model file to local days (≥18 valid hours), matched each DOE station, and calculated Pearson/Spearman correlation, OLS, paired error metrics, calendar-block uncertainty, matched monthly and deseasonalized correlations, and chronological held-out calibration. See [methods and results](research/MERRA_EXPLORATORY.md), the [notebook](research/DOE_MERRA_exploratory.ipynb), and the [approved aggregate result tables](research/merra_results/). Six software tests passed. The plotting code generates daily and monthly 1:1 scatter panels with OLS fits; full-resolution figures and raw/paired daily-level data are retained privately. This supplements, but does not replace, future quality-filtered station-specific validation; one all-quality model cell was reused for every station and the available series ends 2023-11-06. The draft remains unmerged.
