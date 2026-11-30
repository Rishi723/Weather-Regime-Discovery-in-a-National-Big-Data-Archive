# Data Dictionary & Variable Specifications

**Project:** Weather Regime Discovery in a National Big Data Archive  
**Problem ID:** SIH26069 (Smart India Hackathon 2026)  
**Organization:** Ministry of Earth Sciences (MoES)

---

## 1. Study Domain & Grid Geometry

The geographic domain is designed to cover the entire Indian landmass, surrounding maritime basins (Arabian Sea, Bay of Bengal, northern Indian Ocean), and neighboring orographic boundaries (Himalayas, Tibetan plateau margin):

| Coordinate Parameter | Value | Details |
| :--- | :---: | :--- |
| **Northern Boundary** | $37.0^\circ\text{N}$ | Northern Kashmir, Karakoram, and Western Himalayas |
| **Southern Boundary** | $6.0^\circ\text{N}$ | Southern tip of peninsular India, Sri Lanka, equatorial Indian Ocean |
| **Western Boundary** | $68.0^\circ\text{E}$ | Eastern Arabian Sea, Gujarat coast, Pakistan border |
| **Eastern Boundary** | $98.0^\circ\text{E}$ | Northeast India (Arunachal Pradesh), Myanmar border, Bay of Bengal |
| **Spatial Resolution** | $0.25^\circ \times 0.25^\circ$ | Native ERA5 single-level regular latitude-longitude grid |
| **Latitude Grid Points** | $125$ | $[37.00, 36.75, \dots, 6.00]^\circ\text{N}$ |
| **Longitude Grid Points**| $121$ | $[68.00, 68.25, \dots, 98.00]^\circ\text{E}$ |
| **Total Grid Cells** | $15,125$ | $125 \times 121$ spatial locations per time step |

---

## 2. Seven Raw Input ERA5 Variables

ERA5 hourly single-level reanalysis data is ingested directly from the Copernicus Climate Data Store (CDS):

| # | Short Name | GRIB paramId | CF Standard Name | ECMWF Unit | Physical Range in Domain | Meteorological Significance |
| :-: | :--- | :-: | :--- | :---: | :---: | :--- |
| 1 | `t2m` | 167 | `air_temperature` | $\text{K}$ | $220.0\text{ K} – 330.0\text{ K}$ | 2-metre air temperature; primary thermodynamic metric for sensible heating and cold waves. |
| 2 | `d2m` | 168 | `dew_point_temperature` | $\text{K}$ | $210.0\text{ K} – 310.0\text{ K}$ | 2-metre dewpoint temperature; measures absolute atmospheric moisture content at surface. |
| 3 | `tp` | 228 | `precipitation_amount` | $\text{m}$ | $0.0\text{ m} – 0.5\text{ m/hr}$ | Total precipitation; hourly convective and stratiform accumulation from forecast step. |
| 4 | `u10` | 165 | `eastward_wind` | $\text{m s}^{-1}$ | $-40.0 – +40.0\text{ m s}^{-1}$ | 10-metre eastward (zonal) wind component; captures westerly monsoon flow and easterly jets. |
| 5 | `v10` | 166 | `northward_wind` | $\text{m s}^{-1}$ | $-40.0 – +40.0\text{ m s}^{-1}$ | 10-metre northward (meridional) wind component; tracks cross-equatorial Somali jet pulses. |
| 6 | `msl` | 151 | `air_pressure_at_mean_sea_level` | $\text{Pa}$ | $94,000 – 106,000\text{ Pa}$ | Mean sea level pressure; maps synoptic depressions, lows, troughs, and anticyclonic highs. |
| 7 | `tcc` | 164 | `cloud_area_fraction` | Dimensionless | $0.0 – 1.0$ | Total cloud cover fraction; optical cloud coverage across all atmospheric layers. |

---

## 3. Eleven Derived Daily Physical Features

Hourly observations are aggregated into 11 physical daily features defined on UTC calendar days:

| Feature Name | Derived From | Aggregation Formula & Mathematical Definition | Output Unit | Valid Physical Bounds |
| :--- | :--- | :--- | :---: | :---: |
| `temperature_mean` | `t2m` | $\bar{T} = \frac{1}{24} \sum_{h=0}^{23} (T_h - 273.15)$ | $^\circ\text{C}$ | $[-35.0, +55.0]$ |
| `temperature_min` | `t2m` | $T_{\text{min}} = \min_{h} (T_h - 273.15)$ | $^\circ\text{C}$ | $[-45.0, +45.0]$ |
| `temperature_max` | `t2m` | $T_{\text{max}} = \max_{h} (T_h - 273.15)$ | $^\circ\text{C}$ | $[-30.0, +60.0]$ |
| `dewpoint_mean` | `d2m` | $\bar{T}_d = \frac{1}{24} \sum_{h=0}^{23} (T_{d,h} - 273.15)$ | $^\circ\text{C}$ | $[-50.0, +35.0]$ |
| `relative_humidity_mean` | `t2m`, `d2m` | $\bar{RH} = \frac{1}{24} \sum_{h=0}^{23} \text{clip}\left(100.0 \times \frac{e(T_{d,h})}{e_s(T_h)}, 0.0, 100.0\right)$ | $\%$ | $[0.0, 100.0]$ |
| `precipitation_total_mm`| `tp` | $P_{\text{daily}} = \sum_{h=0}^{23} \text{tp}_h \times 1000.0$ | $\text{mm/day}$ | $[0.0, 1500.0]$ |
| `wind_speed_mean` | `u10`, `v10` | $\bar{ws} = \frac{1}{24} \sum_{h=0}^{23} \sqrt{u_{10,h}^2 + v_{10,h}^2}$ | $\text{m/s}$ | $[0.0, 60.0]$ |
| `wind_u_mean` | `u10` | $\bar{u}_{10} = \frac{1}{24} \sum_{h=0}^{23} u_{10,h}$ | $\text{m/s}$ | $[-40.0, +40.0]$ |
| `wind_v_mean` | `v10` | $\bar{v}_{10} = \frac{1}{24} \sum_{h=0}^{23} v_{10,h}$ | $\text{m/s}$ | $[-40.0, +40.0]$ |
| `mean_sea_level_pressure_hpa` | `msl` | $\bar{P}_{\text{msl}} = \frac{1}{24} \sum_{h=0}^{23} \frac{\text{msl}_h}{100.0}$ | $\text{hPa}$ | $[920.0, 1060.0]$ |
| `cloud_cover_mean` | `tcc` | $\bar{tcc} = \frac{1}{24} \sum_{h=0}^{23} \text{tcc}_h$ | Fraction | $[0.0, 1.0]$ |

---

## 4. Feature Selection: Core Predictors vs. Auxiliary Diagnostics

To prevent multicollinearity from distorting EOF/PCA variance and Euclidean distances in clustering, features are divided into two operational tiers:

### Tier 1: Core Predictor Vector (6 Features for PCA & Clustering)
1. `temperature_mean` (Thermal sensible state)
2. `relative_humidity_mean` (Boundary layer moisture saturation)
3. `precipitation_total_mm` (Convective/stratiform latent release, transformed via $\ln(1+P)$)
4. `wind_u_mean` (Zonal momentum & monsoon westerly flow)
5. `wind_v_mean` (Meridional momentum & cross-equatorial transport)
6. `mean_sea_level_pressure_hpa` (Synoptic pressure gradients & cyclonic/anticyclonic vorticity)

*Total Dimensionality per Observation Day*: $6 \text{ variables} \times 15,125 \text{ grid points} = \mathbf{90,750 \text{ spatial features}}$.

### Tier 2: Auxiliary Diagnostic Variables (5 Features for Profiling)
1. `temperature_min`: Pruned from PCA due to collinearity ($r = +0.992$ with $T_{\text{mean}}$). Retained to detect cold waves.
2. `temperature_max`: Pruned from PCA due to collinearity ($r = +0.995$ with $T_{\text{mean}}$). Retained to detect heat waves.
3. `dewpoint_mean`: Highly correlated with RH and temperature. Retained for thermodynamic sounding checks.
4. `wind_speed_mean`: Scalar speed averages out directional wind shear. Retained for total kinetic energy diagnostics.
5. `cloud_cover_mean`: Correlated with RH and precipitation. Retained for radiative flux composites.

---

## 5. Automated Data Quality & Bound Thresholds

The pipeline executes an 8-point quality check on every processed NetCDF file (`validate_yearly.py`). A file fails validation if any of the following physical rules are breached:

1. **Temporal Completeness**: Exactly 365 daily timestamps (366 in leap years) with no duplicate dates or gaps.
2. **Coordinate Alignment**: Latitude array matches $125$ points ($37.0^\circ\text{N} \to 6.0^\circ\text{N}$, $\Delta = -0.25^\circ$), Longitude array matches $121$ points ($68.0^\circ\text{E} \to 98.0^\circ\text{E}$, $\Delta = +0.25^\circ$).
3. **Zero NaN / Inf Policy**: $0$ missing, null, NaN, or Infinite values across all $11 \times 15,125 \times N_{\text{days}}$ array cells.
4. **Thermal Consistency**: For every spatial point and day:
   $$T_{\text{min}}(t, y, x) \le T_{\text{mean}}(t, y, x) \le T_{\text{max}}(t, y, x)$$
5. **Wind Speed Consistency**: Mean scalar speed must be greater than or equal to the vector magnitude of mean components:
   $$\bar{ws}(t, y, x) \ge \sqrt{\bar{u}_{10}^2(t, y, x) + \bar{v}_{10}^2(t, y, x)} - 10^{-4}$$
6. **Precipitation Non-Negativity**: $P_{\text{daily}}(t, y, x) \ge 0.0\text{ mm}$.
7. **Relative Humidity Clamping**: $0.0\% \le \bar{RH}(t, y, x) \le 100.0\%$.
8. **Pressure Bounds**: $920.0\text{ hPa} \le \bar{P}_{\text{msl}}(t, y, x) \le 1060.0\text{ hPa}$.
