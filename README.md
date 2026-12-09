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
