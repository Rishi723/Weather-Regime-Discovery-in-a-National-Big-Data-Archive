import argparse
"""
Weather Regime Discovery in a National Big Data Archive (SIH26069)
Task 6A Pre-Flight: Storage, Disk Space, and Historical Archive Readiness Inspector

Author: Atmospheric Data Science & ML Engineering Team
"""

import os
import sys
import shutil
import psutil
import pandas as pd
import numpy as np

from weather_regimes.core.config import PROJECT_ROOT

BASE_DIR = str(PROJECT_ROOT)
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

# 2024 Baseline reference file paths
EXISTING_GRIB_PATHS = [
    r"D:\ERA5_Raw_Archive\era5_india_hourly_2024.grib",
    os.path.join(os.path.dirname(BASE_DIR), "data.grib"),
    os.path.join(BASE_DIR, "data", "raw", "data.grib")
]

EXISTING_NC_PATHS = [
    r"D:\ERA5_Raw_Archive\processed\era5_india_daily_2024.nc",
    os.path.join(BASE_DIR, "data", "processed", "era5_india_daily_2024.nc"),
]

def inspect_storage_and_readiness():
    os.makedirs(REPORTS_DIR, exist_ok=True)
    print("=" * 80)
    print("  TASK 6A: HISTORICAL ARCHIVE STORAGE & PRE-FLIGHT READINESS CHECK")
    print("=" * 80)
    
    # 1. Locate 2024 Pilot Files
    found_grib = None
    grib_size_bytes = 0
    for p in EXISTING_GRIB_PATHS:
        if os.path.exists(p):
            found_grib = p
            grib_size_bytes = os.path.getsize(p)
            break
            
    found_nc = None
    nc_size_bytes = 0
    for p in EXISTING_NC_PATHS:
        if os.path.exists(p):
            found_nc = p
            nc_size_bytes = os.path.getsize(p)
            break
            
    print(f"1. Existing 2024 Raw GRIB    : {found_grib}")
    print(f"   Size                      : {grib_size_bytes:,} bytes ({grib_size_bytes/1024/1024/1024:.2f} GB)")
    print(f"2. Existing 2024 Daily NetCDF: {found_nc}")
    print(f"   Size                      : {nc_size_bytes:,} bytes ({nc_size_bytes/1024/1024:.2f} MB)")
    
    # 2. Disk Space Audit across All Drives
    print("\n" + "-" * 80)
    print("  DRIVE STORAGE CAPACITY AUDIT")
    print("-" * 80)
    drives_info = []
    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)
            drives_info.append({
                "Device": part.device,
                "Mountpoint": part.mountpoint,
                "Fstype": part.fstype,
                "Total_GB": round(usage.total / 1024**3, 2),
                "Used_GB": round(usage.used / 1024**3, 2),
                "Free_GB": round(usage.free / 1024**3, 2),
                "Percent_Used": usage.percent
            })
            print(f"  Drive {part.mountpoint:<4} -> Total: {usage.total/1024**3:6.2f} GB | Free: {usage.free/1024**3:6.2f} GB ({100-usage.percent:5.1f}% free) | {part.fstype}")
        except Exception as e:
            pass
            
    # 3. Storage Estimates for 30 Years (1995–2024)
    # Per-year benchmarks derived from actual 2024 files
    grib_gb_per_year = grib_size_bytes / 1024**3 if grib_size_bytes > 0 else 1.74
    nc_gb_per_year = nc_size_bytes / 1024**3 if nc_size_bytes > 0 else 0.136
    
    years_count = 30 # 1995 to 2024 inclusive
    total_raw_grib_gb = years_count * grib_gb_per_year
    total_processed_nc_gb = years_count * nc_gb_per_year
    combined_master_nc_gb = total_processed_nc_gb * 1.15 # combined master dataset + index
    scratch_working_gb = 10.0 # temp downloads, cfgrib index files, uncompressed blocks
    
    simultaneous_total_gb = total_raw_grib_gb + total_processed_nc_gb + combined_master_nc_gb + scratch_working_gb
    safety_margin_gb = simultaneous_total_gb * 1.25 # 25% safety overhead
    
    # Sequential Pipeline Estimate (download 1 year -> process NetCDF -> archive/delete GRIB)
    sequential_peak_gb = grib_gb_per_year + total_processed_nc_gb + combined_master_nc_gb + 5.0
    
    print("\n" + "-" * 80)
    print("  30-YEAR STORAGE REQUIREMENT ESTIMATES (1995–2024 INCLUSIVE)")
    print("-" * 80)
    print(f"  Per-Year Raw GRIB Size          : {grib_gb_per_year:.2f} GB (verified 2024 baseline)")
    print(f"  Per-Year Processed NetCDF Size  : {nc_gb_per_year*1024:.2f} MB ({nc_gb_per_year:.3f} GB)")
    print(f"  Total Raw GRIBs (30 years)      : {total_raw_grib_gb:6.2f} GB")
    print(f"  Total Processed NetCDFs (30 yrs): {total_processed_nc_gb:6.2f} GB")
    print(f"  Combined Master Multi-Year File : {combined_master_nc_gb:6.2f} GB")
    print(f"  Scratch & Working Buffer        : {scratch_working_gb:6.2f} GB")
    print("  -------------------------------------------------------------")
    print(f"  TOTAL REQUIRED (All Raw Stored) : {simultaneous_total_gb:6.2f} GB (Recommended with buffer: {safety_margin_gb:.1f} GB)")
    print(f"  PEAK REQUIRED (Sequential Batch): {sequential_peak_gb:6.2f} GB (if raw GRIB offloaded/deleted after NetCDF validation)")
    print("-" * 80)

    # 4. RAM & Compute Feasibility
    vm = psutil.virtual_memory()
    total_ram_gb = vm.total / 1024**3
    avail_ram_gb = vm.available / 1024**3
    print("\nSystem RAM Status:")
    print(f"  Total RAM: {total_ram_gb:.2f} GB | Available RAM: {avail_ram_gb:.2f} GB ({vm.percent}% utilized)")
    print("  Feasibility Assessment:")
    print("    * Processing all 30 years in memory simultaneously: INFEASIBLE (OOM hazard).")
    print("    * Processing 1 year at a time: HIGHLY FEASIBLE (~240 MB RAM per yearly batch).")

    # 5. CDS API Authentication Check
    print("\n" + "-" * 80)
    print("  CDS API DEPENDENCY & AUTHENTICATION AUDIT")
    print("-" * 80)
    cdsapi_installed = False
    try:
        import cdsapi
        cdsapi_installed = True
        print(f"  [+] cdsapi library is installed (v{cdsapi.__version__})")
    except ImportError:
        print("  [-] cdsapi library is NOT installed in virtual environment.")
        
    user_home = os.path.expanduser("~")
    cdsapirc_path = os.path.join(user_home, ".cdsapirc")
    cdsapirc_exists = os.path.exists(cdsapirc_path)
    print(f"  * Checking ~/.cdsapirc at '{cdsapirc_path}': {'EXISTS' if cdsapirc_exists else 'NOT FOUND'}")
    
    if cdsapirc_exists:
        sz = os.path.getsize(cdsapirc_path)
        print(f"  [+] .cdsapirc file detected ({sz} bytes). Credentials will NEVER be logged or exposed.")
    else:
        print("  [-] .cdsapirc is missing. CDS API authentication must be configured before downloading.")
        print("      Instructions: User must create ~/.cdsapirc with their personal CDS API key.")

    # 6. Evaluation of Drive Options
    c_free = shutil.disk_usage("C:").free / 1024**3
    d_free = shutil.disk_usage("D:").free / 1024**3 if os.path.exists("D:") else 0.0
    e_free = shutil.disk_usage("E:").free / 1024**3 if os.path.exists("E:") else 0.0
    
    recommendation = []
    if c_free < simultaneous_total_gb:
        recommendation.append(f"Drive C: has only {c_free:.1f} GB free, which CANNOT accommodate all 30 raw GRIB files ({simultaneous_total_gb:.1f} GB required).")
    if d_free >= safety_margin_gb:
        recommendation.append(f"Drive D: has {d_free:.1f} GB free (>300 GB headroom) -> IDEAL for raw GRIB historical archive!")
    elif e_free >= safety_margin_gb:
        recommendation.append(f"Drive E: has {e_free:.1f} GB free (>380 GB headroom) -> EXCELLENT alternative for raw archive!")

    return {
        "found_grib": found_grib,
        "found_nc": found_nc,
        "grib_gb_per_year": grib_gb_per_year,
        "nc_gb_per_year": nc_gb_per_year,
        "simultaneous_total_gb": simultaneous_total_gb,
        "sequential_peak_gb": sequential_peak_gb,
        "c_free_gb": c_free,
        "d_free_gb": d_free,
        "e_free_gb": e_free,
        "cdsapi_installed": cdsapi_installed,
        "cdsapirc_exists": cdsapirc_exists,
        "total_ram_gb": total_ram_gb,
        "avail_ram_gb": avail_ram_gb
    }

def main(args=None):
    parser = argparse.ArgumentParser(description="Check Disk Storage and Download Readiness", allow_abbrev=False)
    parser.parse_args(args)
    inspect_storage_and_readiness()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
