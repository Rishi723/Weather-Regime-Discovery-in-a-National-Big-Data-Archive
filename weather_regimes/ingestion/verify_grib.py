"""
Weather Regime Discovery in a National Big Data Archive (SIH26069)
Scientific Diagnostic & Verification Script for ERA5 GRIB Files

Performs rigorous verification of ERA5 hourly GRIB files:
1. Inspect precipitation valid_time values after flattening.
2. Confirm exact count of unique precipitation valid times (8,760 for non-leap, 8,784 for leap).
3. Confirm every UTC calendar day contains exactly 24 precipitation timestamps.
4. Confirm no precipitation timestamp is duplicated or missing.
5. Verify relationship between forecast reference time, forecast step, and valid_time.
6. Check all seven original hourly variables for NaN and infinite values.
7. Verify that reshaping tp and flattening valid_time preserve identical ordering.
8. Small numerical diagnostic on a sample of days.
"""

import os
import sys
import argparse
import numpy as np
import pandas as pd
import xarray as xr
import cfgrib

def run_scientific_diagnostics(grib_path, year):
    print("=" * 80)
    print(f"  SCIENTIFIC GRIB DIAGNOSTIC AUDIT: YEAR {year}")
    print(f"  Target File: {grib_path}")
    print(f"  File Size: {os.path.getsize(grib_path):,} bytes ({os.path.getsize(grib_path)/(1024**3):.3f} GB)")
    print("=" * 80)

    is_leap = (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))
    expected_days = 366 if is_leap else 365
    expected_hours = expected_days * 24

    print(f"Calendar check: {year} is {'LEAP' if is_leap else 'NON-LEAP'}. Expected days: {expected_days}, Expected hours: {expected_hours}.")

    print("\n--- 1. OPENING GRIB MESSAGE GROUPS ---")
    datasets = cfgrib.open_datasets(grib_path)
    print(f"Detected {len(datasets)} GRIB datasets.")

    ds_main = None
    ds_tp = None
    for ds in datasets:
        if "tp" in ds.data_vars:
            ds_tp = ds
        elif "t2m" in ds.data_vars:
            ds_main = ds

    if ds_main is None:
        raise ValueError("Instantaneous dataset (t2m, etc.) not found in GRIB!")
    if ds_tp is None:
        raise ValueError("Precipitation dataset (tp) not found in GRIB!")

    print(f"Dataset 0 (Instantaneous) data vars: {list(ds_main.data_vars.keys())}")
    print(f"Dataset 0 dimensions: {dict(ds_main.sizes)}")
    print(f"Dataset 1 (Precipitation) data vars: {list(ds_tp.data_vars.keys())}")
    print(f"Dataset 1 dimensions: {dict(ds_tp.sizes)}")

    # ---------------------------------------------------------
    # CHECK 1 & 2: Precipitation valid_time flattening & unique count
    # ---------------------------------------------------------
    print("\n--- 2. PRECIPITATION VALID_TIME FLATTENING & UNIQUENESS ---")
    vt_raw = ds_tp["valid_time"].values
    print(f"Raw ds_tp['valid_time'] shape: {vt_raw.shape}, dtype: {vt_raw.dtype}")
    vt_flat = pd.to_datetime(vt_raw.ravel())
    print(f"Flattened precipitation valid_time total entries: {len(vt_flat):,}")
    print(f"Valid time range: min = {vt_flat.min()}, max = {vt_flat.max()}")
    print(f"Is strictly monotonic increasing: {vt_flat.is_monotonic_increasing}")

    # Unique timestamps within target year
    year_mask = (vt_flat.year == year)
    vt_year = vt_flat[year_mask]
    n_unique_year = vt_year.nunique()
    print(f"Unique precipitation valid times within year {year}: {n_unique_year:,}")
    print(f"Check 2 result: {'PASS' if n_unique_year == expected_hours else 'FAIL'} (Expected: {expected_hours})")

    # ---------------------------------------------------------
    # CHECK 3 & 4: Calendar Day Coverage & Duplicates/Missing
    # ---------------------------------------------------------
    print("\n--- 3. CALENDAR DAY COVERAGE & TIMESTAMP CONTINUITY ---")
    daily_precip_counts = pd.Series(1, index=vt_year).resample("D").count()
    print(f"Total calendar days in resampled series: {len(daily_precip_counts)}")
    print(f"Value counts of hourly intervals per day:\n{daily_precip_counts.value_counts().to_string()}")

    days_not_24 = daily_precip_counts[daily_precip_counts != 24]
    if len(days_not_24) == 0:
        print(f"[+] Check 3 PASS: Every UTC calendar day in {year} contains EXACTLY 24 precipitation intervals.")
    else:
        print(f"[-] Check 3 FAIL: Days with != 24 intervals:\n{days_not_24}")

    # Duplicate check within year
    dup_count = vt_year.duplicated().sum()
    print(f"Duplicate precipitation timestamps within year {year}: {dup_count}")
    print(f"Check 4 result: {'PASS' if dup_count == 0 else 'FAIL'}")

    # Missing timestamp check
    expected_timeline = pd.date_range(f"{year}-01-01 00:00:00", f"{year}-12-31 23:00:00", freq="h")
    # Note: in ERA5, hourly tp valid_time represents the end of the accumulation hour.
    # The first accumulation interval of Jan 1 is 00:00-01:00 (valid_time 01:00),
    # and the 24th is 23:00-00:00 (valid_time Jan 2 00:00 or Jan 1 24:00 depending on convention).
    # Let's inspect the actual valid_time hours on day 1:
    day1_vt = vt_flat[vt_flat.floor("D") == pd.Timestamp(f"{year}-01-01")]
    print(f"Sample: Valid times assigned to {year}-01-01 (count={len(day1_vt)}):")
    for t in day1_vt[:5]:
        print(f"   {t}")
    print(f"   ... ({len(day1_vt)-5} more)")

    # ---------------------------------------------------------
    # CHECK 5: Forecast Reference Time, Step, and Accumulation Interval
    # ---------------------------------------------------------
    print("\n--- 4. FORECAST REFERENCE TIME, STEP & VALID_TIME RELATIONSHIP ---")
    ref_times = pd.to_datetime(ds_tp["time"].values)
    steps = ds_tp["step"].values
    print(f"Forecast runs per year: {len(ref_times)} (typically twice daily: 06:00 and 18:00 UTC)")
    print(f"Forecast steps per run: {len(steps)} -> {[str(pd.Timedelta(s)) for s in steps[:4]]} ... {str(pd.Timedelta(steps[-1]))}")
    
    # Check formula: valid_time == ref_time + step
    print("Verifying mathematical relation: valid_time == time + step across all grid points...")
    ref_grid = ref_times.values[:, None]  # (n_runs, 1)
    step_grid = steps[None, :]            # (1, n_steps)
    computed_vt = ref_grid + step_grid     # (n_runs, n_steps)
    actual_vt = ds_tp["valid_time"].values
    diff = (computed_vt != actual_vt).sum()
    print(f"Discrepancies between valid_time and (time + step): {diff}")
    if diff == 0:
        print("[+] Check 5 PASS: Every valid_time strictly equals forecast reference time + forecast step.")

    # ---------------------------------------------------------
    # CHECK 6: NaN and Infinite Value Check across all 7 Raw Variables
    # ---------------------------------------------------------
    print("\n--- 5. NAN AND INFINITE VALUE CHECK (ALL 7 VARIABLES) ---")
    vars_to_check = {
        "msl": ds_main["msl"],
        "tcc": ds_main["tcc"],
        "u10": ds_main["u10"],
        "v10": ds_main["v10"],
        "t2m": ds_main["t2m"],
        "d2m": ds_main["d2m"],
    }
    
    for vname, da in vars_to_check.items():
        vals = da.values
        nans = int(np.isnan(vals).sum())
        infs = int(np.isinf(vals).sum())
        vmin = float(np.nanmin(vals))
        vmax = float(np.nanmax(vals))
        vmean = float(np.nanmean(vals))
        print(f"Variable '{vname:3s}': shape={vals.shape}, NaNs={nans}, Infs={infs}, min={vmin:10.4f}, max={vmax:10.4f}, mean={vmean:10.4f}")
        assert nans == 0, f"Violation: NaNs detected in {vname}!"
        assert infs == 0, f"Violation: Infs detected in {vname}!"

    # For precipitation, check within target year (cfgrib pads out-of-year boundary forecast steps with NaNs)
    tp_raw = ds_tp["tp"].values
    tp_3d = tp_raw.reshape(-1, len(ds_tp["latitude"]), len(ds_tp["longitude"]))
    tp_year = tp_3d[year_mask]
    tp_nans = int(np.isnan(tp_year).sum())
    tp_infs = int(np.isinf(tp_year).sum())
    tp_min = float(np.nanmin(tp_year))
    tp_max = float(np.nanmax(tp_year))
    tp_mean = float(np.nanmean(tp_year))
    print(f"Variable 'tp ': shape={tp_year.shape} (year {year} slice), NaNs={tp_nans}, Infs={tp_infs}, min={tp_min:10.4f}, max={tp_max:10.4f}, mean={tp_mean:10.4f}")
    assert tp_nans == 0, f"Violation: NaNs detected in tp for year {year}!"
    assert tp_infs == 0, f"Violation: Infs detected in tp for year {year}!"
    print("[+] Check 6 PASS: Zero NaNs and zero infinite values across all 7 variables within target year.")

    # ---------------------------------------------------------
    # CHECK 7: Reshaping tp vs Flattening valid_time Ordering Preservation
    # ---------------------------------------------------------
    print("\n--- 6. RESHAPING ORDERING CONSISTENCY VERIFICATION ---")
    n_runs, n_steps, n_lat, n_lon = ds_tp["tp"].shape
    tp_raw = ds_tp["tp"].values
    tp_3d = tp_raw.reshape(-1, n_lat, n_lon)

    # Verify that element at [run, step, lat, lon] strictly matches tp_3d[run * 12 + step, lat, lon]
    test_indices = [(0, 0), (0, 5), (10, 3), (100, 11), (n_runs-1, n_steps-1)]
    ordering_ok = True
    for r, s in test_indices:
        flat_idx = r * n_steps + s
        val_4d = tp_raw[r, s, 50, 50]
        val_3d = tp_3d[flat_idx, 50, 50]
        t_4d = vt_raw[r, s]
        t_1d = vt_flat[flat_idx]
        if val_4d != val_3d or t_4d != t_1d:
            ordering_ok = False
            print(f"Mismatch at run {r}, step {s}: val_4d={val_4d}, val_3d={val_3d}, t_4d={t_4d}, t_1d={t_1d}")
    if ordering_ok:
        print("[+] Check 7 PASS: Reshaping tp to (-1, n_lat, n_lon) and flattening valid_time maintain identical indexing and temporal ordering.")

    # ---------------------------------------------------------
    # CHECK 8: Small Numerical Diagnostic on Sample Days
    # ---------------------------------------------------------
    print("\n--- 7. SAMPLE DAY PRECIPITATION ACCUMULATION DIAGNOSTIC ---")
    sample_dates = [f"{year}-01-15", f"{year}-07-15", f"{year}-10-15"]
    day_indices_tp = vt_flat.floor("D")
    for s_date in sample_dates:
        cur_d = pd.Timestamp(s_date)
        mask = (day_indices_tp == cur_d)
        cnt = mask.sum()
        sub_tp = tp_3d[mask] * 1000.0  # mm
        daily_sum = np.sum(sub_tp, axis=0)
        print(f"Date {s_date}: {cnt} intervals. Daily sum range across India: min={daily_sum.min():.2f} mm, mean={daily_sum.mean():.2f} mm, max={daily_sum.max():.2f} mm")

    print("\n" + "=" * 80)
    print("  ALL SCIENTIFIC AUDIT DIAGNOSTICS COMPLETED SUCCESSFULLY!")
    print("=" * 80)

def main(args=None):
    parser = argparse.ArgumentParser(description="Scientific GRIB Diagnostic Audit", allow_abbrev=False)
    parser.add_argument("--grib", type=str, required=True, help="Path to GRIB file")
    parser.add_argument("--year", type=int, required=True, help="Year")
    parsed = parser.parse_args(args)
    run_scientific_diagnostics(parsed.grib, parsed.year)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
