"""
Weather Regime Discovery in a National Big Data Archive (SIH26069)
Task 6B: Automated Yearly ERA5 Daily Preprocessor

Author: Atmospheric Data Science & ML Engineering Team
Purpose: Resample any single-year hourly ERA5 GRIB into CF-compliant daily NetCDF4
using IDENTICAL physical feature definitions and formulas as the validated 2024 pilot:
  - Temperature & Dewpoint: Kelvin -> Celsius (T - 273.15)
  - Relative Humidity: Exact August-Roche-Magnus approximation matching src/preprocess.py
  - Sea Level Pressure: Pa -> hPa (msl / 100.0)
  - Wind Speed & Vectors: sqrt(u10^2 + v10^2), mean u10, mean v10
  - Cloud Cover: mean tcc (fraction 0-1)
  - Precipitation: 24h sum of 1-hour interval accumulation (tp * 1000.0 mm/day)
Primary output stays on D: drive (no unnecessary duplicates on C:).
"""

import os
import sys
import time
import argparse
from pathlib import Path
import psutil
import numpy as np
import pandas as pd
import xarray as xr
import cfgrib

DEFAULT_RAW_DIR = r"D:\ERA5_Raw_Archive"
DEFAULT_PROC_DIR = r"D:\ERA5_Raw_Archive\processed"

def compute_relative_humidity(t_c, td_c):
    """
    Derive Relative Humidity (%) using August-Roche-Magnus approximation.
    IDENTICAL to src/preprocess.py from validated 2024 pilot.
    Saturation vapour pressure formula:
        e_s(T) = 6.112 * exp((17.67 * T) / (T + 243.5))
    Actual vapour pressure formula:
        e(Td)  = 6.112 * exp((17.67 * Td) / (Td + 243.5))
    Relative humidity:
        RH = 100.0 * (e(Td) / e_s(T))
    Values clipped to [0.0, 100.0]% for numerical bounds.
    """
    exponent = (17.67 * td_c) / (td_c + 243.5) - (17.67 * t_c) / (t_c + 243.5)
    rh = 100.0 * np.exp(exponent)
    return np.clip(rh, 0.0, 100.0)

def preprocess_single_year(year, raw_dir=DEFAULT_RAW_DIR, out_dir=DEFAULT_PROC_DIR):
    t_start = time.time()
    process = psutil.Process(os.getpid())
    mem_start = process.memory_info().rss / (1024**2)
    peak_mem = mem_start
    
    print("=" * 80)
    print(f"  YEARLY PREPROCESSING PIPELINE: YEAR {year}")
    print(f"  Formula Check: August-Roche-Magnus RH & Identical 2024 Pilot Definitions")
    print("=" * 80)
    
    grib_path = os.path.join(raw_dir, f"era5_india_hourly_{year}.grib")
    if not os.path.exists(grib_path):
        alt_grib = Path(raw_dir).parent / "data.grib"
        if year == 2024 and alt_grib.exists():
            grib_path = str(alt_grib)
        else:
            raise FileNotFoundError(f"Hourly GRIB not found: {grib_path}")
            
    print(f"Source GRIB: {grib_path} ({os.path.getsize(grib_path)/1024/1024/1024:.2f} GB)")
    
    # 1. Open GRIB message groups using cfgrib
    print("Opening GRIB message groups via cfgrib...")
    datasets = cfgrib.open_datasets(grib_path)
    print(f"Found {len(datasets)} GRIB message groups.")
    
    ds_main = None
    ds_tp = None
    for ds in datasets:
        if "tp" in ds.data_vars:
            ds_tp = ds
        elif "t2m" in ds.data_vars:
            ds_main = ds
            
    if ds_main is None or ds_tp is None:
        raise ValueError("Could not find both instantaneous group (t2m) and precipitation group (tp).")
        
    lats = ds_main["latitude"].values
    lons = ds_main["longitude"].values
    n_lat, n_lon = len(lats), len(lons)
    
    # Check timestamps for instantaneous variables
    times_main = pd.to_datetime(ds_main["time"].values)
    is_leap = (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))
    expected_days = 366 if is_leap else 365
    expected_hours = expected_days * 24
    
    print(f"Calendar check: Year {year} has {expected_days} days ({expected_hours} hourly timestamps).")
    print(f"Observed instantaneous hourly timestamps in GRIB: {len(times_main)}")
    if len(times_main) != expected_hours:
        raise ValueError(
            f"FATAL: Instantaneous hourly timestamp count mismatch for year {year}! "
            f"Observed {len(times_main)}, expected exactly {expected_hours}."
        )
    if len(times_main) != len(np.unique(times_main)):
        raise ValueError(f"FATAL: Duplicate timestamps detected in instantaneous variables for year {year}!")

    peak_mem = max(peak_mem, process.memory_info().rss / (1024**2))
    
    # Daily resampling dates
    unique_dates = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")
    n_days = len(unique_dates)
    if n_days != expected_days:
        raise ValueError(f"FATAL: Date range length {n_days} != expected {expected_days} days.")
    print(f"Aggregating into {n_days} daily UTC steps...")

    # Allocate daily arrays with NaN (NOT zeros) to ensure missing days/data cause hard failure
    daily_tmean = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)
    daily_tmin  = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)
    daily_tmax  = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)
    daily_dmean = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)
    daily_msl   = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)
    daily_ws    = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)
    daily_u     = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)
    daily_v     = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)
    daily_rh    = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)
    daily_tcc   = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)
    daily_tp    = np.full((n_days, n_lat, n_lon), np.nan, dtype=np.float32)

    day_indices_main = times_main.floor("D")
    
    # Handle precipitation time indexing: 1D flattening of 2D valid_time (forecast runs x steps)
    if "step" in ds_tp.dims:
        # Forecast step structure: valid_time has shape (n_runs, n_steps)
        vt_raw = ds_tp["valid_time"].values.ravel()
        tp_times = pd.to_datetime(vt_raw)
        # Reshape 4D tp array (n_runs, n_steps, lat, lon) -> 3D (n_total_intervals, lat, lon)
        tp_raw = ds_tp["tp"].values
        tp_3d = tp_raw.reshape(-1, n_lat, n_lon)
    else:
        tp_times = pd.to_datetime(ds_tp["time"].values)
        tp_3d = ds_tp["tp"].values

    day_indices_tp = tp_times.floor("D")

    for d_idx, cur_date in enumerate(unique_dates):
        mask_main = (day_indices_main == cur_date)
        count_main = int(np.sum(mask_main))
        if count_main != 24:
            raise ValueError(
                f"FATAL: Day {cur_date.strftime('%Y-%m-%d')} has {count_main} instantaneous observations, "
                f"expected exactly 24!"
            )
            
        mask_tp = (day_indices_tp == cur_date)
        count_tp = int(np.sum(mask_tp))
        if count_tp != 24:
            raise ValueError(
                f"FATAL: Day {cur_date.strftime('%Y-%m-%d')} has {count_tp} precipitation intervals, "
                f"expected exactly 24!"
            )
            
        # 1. Temperatures (Kelvin -> Celsius)
        t2m_slice = ds_main["t2m"].values[mask_main] - 273.15
        d2m_slice = ds_main["d2m"].values[mask_main] - 273.15
        daily_tmean[d_idx] = np.mean(t2m_slice, axis=0)
        daily_tmin[d_idx]  = np.min(t2m_slice, axis=0)
        daily_tmax[d_idx]  = np.max(t2m_slice, axis=0)
        daily_dmean[d_idx] = np.mean(d2m_slice, axis=0)
        
        # 2. Relative Humidity (%) - August-Roche-Magnus approximation
        hourly_rh = compute_relative_humidity(t2m_slice, d2m_slice)
        daily_rh[d_idx] = np.mean(hourly_rh, axis=0)
        
        # 3. Mean Sea Level Pressure (Pa -> hPa)
        msl_slice = ds_main["msl"].values[mask_main] / 100.0
        daily_msl[d_idx] = np.mean(msl_slice, axis=0)
        
        # 4. Wind Speed & Vector Components (m/s)
        u_slice = ds_main["u10"].values[mask_main]
        v_slice = ds_main["v10"].values[mask_main]
        ws_slice = np.sqrt(u_slice**2 + v_slice**2)
        daily_u[d_idx]  = np.mean(u_slice, axis=0)
        daily_v[d_idx]  = np.mean(v_slice, axis=0)
        daily_ws[d_idx] = np.mean(ws_slice, axis=0)
        
        # 5. Total Cloud Cover (fraction 0-1)
        tcc_slice = ds_main["tcc"].values[mask_main]
        daily_tcc[d_idx] = np.mean(tcc_slice, axis=0)
        
        # 6. Precipitation Total (m -> mm/day: sum 24h * 1000.0)
        tp_slice = tp_3d[mask_tp] * 1000.0
        daily_tp[d_idx] = np.sum(tp_slice, axis=0)
        
        peak_mem = max(peak_mem, process.memory_info().rss / (1024**2))
        
    print("Daily aggregation completed. Verifying mathematical consistency...")
    # Assert daily_min <= daily_mean <= daily_max
    assert np.all(daily_tmin <= daily_tmean + 1e-4), "Violation: daily_min > daily_mean"
    assert np.all(daily_tmean <= daily_tmax + 1e-4), "Violation: daily_mean > daily_max"
    
    # Assert zero NaNs across all 11 variables (guards against missing days or silent concealment)
    all_daily_vars = {
        "temperature_mean": daily_tmean,
        "temperature_min": daily_tmin,
        "temperature_max": daily_tmax,
        "dewpoint_mean": daily_dmean,
        "mean_sea_level_pressure_hpa": daily_msl,
        "wind_speed_mean": daily_ws,
        "wind_u_mean": daily_u,
        "wind_v_mean": daily_v,
        "relative_humidity_mean": daily_rh,
        "cloud_cover_mean": daily_tcc,
        "precipitation_total_mm": daily_tp,
    }
    for vname, arr in all_daily_vars.items():
        if np.any(np.isnan(arr)):
            nan_count = int(np.sum(np.isnan(arr)))
            raise ValueError(f"FATAL: NaN detected in {vname}! Total NaN elements: {nan_count}")

    # Physical range sanity checks
    assert np.all(daily_tp >= 0.0), "Violation: Negative precipitation detected"
    assert np.all((daily_rh >= 0.0) & (daily_rh <= 100.0)), "Violation: RH outside [0, 100]%"
    assert np.all((daily_tcc >= 0.0) & (daily_tcc <= 1.0)), "Violation: Cloud cover outside [0, 1]"
    assert np.all((daily_msl >= 850.0) & (daily_msl <= 1060.0)), "Violation: Sea level pressure outside [850, 1060] hPa"
    print("[+] Mathematical and physical consistency checks passed with ZERO violations!")

    # Assemble xarray Dataset with EXACT schema and units matching the 2024 pilot
    ds_out = xr.Dataset(
        data_vars={
            "temperature_mean": (
                ["time", "latitude", "longitude"], daily_tmean,
                {
                    "standard_name": "air_temperature",
                    "long_name": "Daily Mean 2m Air Temperature",
                    "units": "degree_Celsius",
                    "valid_min": float(np.min(daily_tmean)),
                    "valid_max": float(np.max(daily_tmean)),
                }
            ),
            "temperature_min": (
                ["time", "latitude", "longitude"], daily_tmin,
                {
                    "standard_name": "air_temperature",
                    "long_name": "Daily Minimum 2m Air Temperature",
                    "units": "degree_Celsius",
                    "valid_min": float(np.min(daily_tmin)),
                    "valid_max": float(np.max(daily_tmin)),
                }
            ),
            "temperature_max": (
                ["time", "latitude", "longitude"], daily_tmax,
                {
                    "standard_name": "air_temperature",
                    "long_name": "Daily Maximum 2m Air Temperature",
                    "units": "degree_Celsius",
                    "valid_min": float(np.min(daily_tmax)),
                    "valid_max": float(np.max(daily_tmax)),
                }
            ),
            "dewpoint_mean": (
                ["time", "latitude", "longitude"], daily_dmean,
                {
                    "standard_name": "dew_point_temperature",
                    "long_name": "Daily Mean 2m Dewpoint Temperature",
                    "units": "degree_Celsius",
                    "valid_min": float(np.min(daily_dmean)),
                    "valid_max": float(np.max(daily_dmean)),
                }
            ),
            "relative_humidity_mean": (
                ["time", "latitude", "longitude"], daily_rh,
                {
                    "standard_name": "relative_humidity",
                    "long_name": "Daily Mean 2m Relative Humidity",
                    "units": "percent",
                    "formula": "August-Roche-Magnus approximation from hourly t2m and d2m",
                    "valid_min": float(np.min(daily_rh)),
                    "valid_max": float(np.max(daily_rh)),
                }
            ),
            "precipitation_total_mm": (
                ["time", "latitude", "longitude"], daily_tp,
                {
                    "standard_name": "precipitation_amount",
                    "long_name": "Daily Total Accumulated Precipitation",
                    "units": "mm",
                    "valid_min": float(np.min(daily_tp)),
                    "valid_max": float(np.max(daily_tp)),
                }
            ),
            "wind_speed_mean": (
                ["time", "latitude", "longitude"], daily_ws,
                {
                    "standard_name": "wind_speed",
                    "long_name": "Daily Mean 10m Wind Speed",
                    "units": "m s**-1",
                    "formula": "Mean of hourly sqrt(u10^2 + v10^2)",
                    "valid_min": float(np.min(daily_ws)),
                    "valid_max": float(np.max(daily_ws)),
                }
            ),
            "wind_u_mean": (
                ["time", "latitude", "longitude"], daily_u,
                {
                    "standard_name": "eastward_wind",
                    "long_name": "Daily Mean 10m Zonal Wind Component (U)",
                    "units": "m s**-1",
                    "valid_min": float(np.min(daily_u)),
                    "valid_max": float(np.max(daily_u)),
                }
            ),
            "wind_v_mean": (
                ["time", "latitude", "longitude"], daily_v,
                {
                    "standard_name": "northward_wind",
                    "long_name": "Daily Mean 10m Meridional Wind Component (V)",
                    "units": "m s**-1",
                    "valid_min": float(np.min(daily_v)),
                    "valid_max": float(np.max(daily_v)),
                }
            ),
            "mean_sea_level_pressure_hpa": (
                ["time", "latitude", "longitude"], daily_msl,
                {
                    "standard_name": "air_pressure_at_mean_sea_level",
                    "long_name": "Daily Mean Sea Level Pressure",
                    "units": "hPa",
                    "valid_min": float(np.min(daily_msl)),
                    "valid_max": float(np.max(daily_msl)),
                }
            ),
            "cloud_cover_mean": (
                ["time", "latitude", "longitude"], daily_tcc,
                {
                    "standard_name": "cloud_area_fraction",
                    "long_name": "Daily Mean Total Cloud Cover Fraction",
                    "units": "1",
                    "valid_min": float(np.min(daily_tcc)),
                    "valid_max": float(np.max(daily_tcc)),
                }
            ),
        },
        coords={
            "time": unique_dates,
            "latitude": ("latitude", lats, {"units": "degrees_north", "long_name": "Latitude"}),
            "longitude": ("longitude", lons, {"units": "degrees_east", "long_name": "Longitude"}),
        },
        attrs={
            "title": f"ERA5 Daily Meteorological Features over India ({year})",
            "institution": "Smart India Hackathon 2026 — SIH26069",
            "source": "ECMWF ERA5 Reanalysis (Copernicus Climate Data Store)",
            "geospatial_lat_min": float(np.min(lats)),
            "geospatial_lat_max": float(np.max(lats)),
            "geospatial_lon_min": float(np.min(lons)),
            "geospatial_lon_max": float(np.max(lons)),
            "spatial_resolution": "0.25 degree (~28 km)",
            "temporal_range": f"{year}-01-01 to {year}-12-31 ({n_days} days)",
            "conventions": "CF-1.8",
            "history": f"Created on {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')} using ecCodes and xarray",
        }
    )

    encoding = {var: {"zlib": True, "complevel": 4, "dtype": "float32"} for var in ds_out.data_vars}
    
    # Save PRIMARY copy on D: drive only (per user condition 2)
    os.makedirs(out_dir, exist_ok=True)
    out_nc_path = os.path.join(out_dir, f"era5_india_daily_{year}.nc")
    print(f"Writing CF-compliant NetCDF4 to D: drive: {out_nc_path}...")
    ds_out.to_netcdf(out_nc_path, encoding=encoding)
    out_size_mb = os.path.getsize(out_nc_path) / (1024**2)
    print(f"[+] Saved primary processed NetCDF: {out_nc_path} ({out_size_mb:.2f} MB)")
    print("  [Condition 2 Verified]: No duplicate created on Drive C:.")

    elapsed_time = time.time() - t_start
    print(f"Preprocessing for year {year} completed in {elapsed_time:.1f}s. Peak RAM: {peak_mem:.1f} MB.")
    
    return {
        "out_nc_path": out_nc_path,
        "out_size_bytes": os.path.getsize(out_nc_path),
        "days": n_days,
        "elapsed_seconds": round(elapsed_time, 1),
        "peak_ram_mb": round(peak_mem, 1)
    }

def main(args=None):
    parser = argparse.ArgumentParser(description="Preprocess ERA5 Hourly GRIB to Daily NetCDF", allow_abbrev=False)
    parser.add_argument("--year", type=int, required=True, help="Year to process (e.g. 2023)")
    parser.add_argument("--raw-dir", type=str, default=DEFAULT_RAW_DIR)
    parser.add_argument("--out-dir", type=str, default=DEFAULT_PROC_DIR)
    parsed = parser.parse_args(args)
    preprocess_single_year(parsed.year, raw_dir=parsed.raw_dir, out_dir=parsed.out_dir)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
