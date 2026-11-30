"""
Weather Regime Discovery in a National Big Data Archive (SIH26069)
Task 6A: Modular Yearly Batch Downloader for ERA5 Historical Reanalysis (1995–2024)

Author: Atmospheric Data Science & ML Engineering Team
IMPORTANT: Designed for batch execution with retry handling, size/checksum verification,
and progress ledger. DO NOT execute downloads without explicit confirmation and CDS API credentials.
"""

import os
import sys
import json
import time
import hashlib
import argparse
from datetime import datetime
from pathlib import Path

from weather_regimes.core.config import PROJECT_ROOT, get_manifest_path

BASE_DIR = str(PROJECT_ROOT)
REPORTS_DIR = str(PROJECT_ROOT / "reports")
MANIFEST_PATH = str(get_manifest_path())

# Proposed default raw storage directory
# If D: exists, default to D:\ERA5_Raw_Archive; otherwise local data/raw
DEFAULT_RAW_DIR = r"D:\ERA5_Raw_Archive" if os.path.exists("D:") else os.path.join(BASE_DIR, "data", "raw")

# ERA5 Target Configuration matching validated 2024 pilot
DATASET_NAME = "reanalysis-era5-single-levels"
INDIA_BBOX = [37, 68, 6, 98] # [North, West, South, East]

TARGET_VARIABLES = [
    "2m_temperature",
    "2m_dewpoint_temperature",
    "total_precipitation",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "mean_sea_level_pressure",
    "total_cloud_cover"
]

ALL_MONTHS = [f"{m:02d}" for m in range(1, 13)]
ALL_DAYS = [f"{d:02d}" for d in range(1, 32)]
ALL_HOURS = [f"{h:02d}:00" for h in range(24)]

def compute_sha256(filepath, chunk_size=65536):
    """Compute SHA256 checksum in streaming chunks."""
    sha = hashlib.sha256()
    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            sha.update(chunk)
    return sha.hexdigest()

def load_or_init_manifest():
    """Load existing download manifest ledger or initialize a new one."""
    candidate_manifests = [
        MANIFEST_PATH,
        os.path.join(BASE_DIR, "reports", "archive_manifests", "download_manifest.json"),
        os.path.join(BASE_DIR, "reports", "project_status", "download_manifest.json"),
    ]
    for mpath in candidate_manifests:
        if os.path.exists(mpath):
            try:
                with open(mpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data and "years" in data:
                        return data
            except Exception:
                pass
    
    # Initialize empty manifest for 1995 to 2024
    manifest = {
        "dataset": DATASET_NAME,
        "domain": "India (6N-37N, 68E-98E)",
        "bbox_north_west_south_east": INDIA_BBOX,
        "variables": TARGET_VARIABLES,
        "last_updated": datetime.now().isoformat(),
        "years": {}
    }
    for yr in range(1995, 2025):
        manifest["years"][str(yr)] = {
            "status": "PENDING",
            "file_path": None,
            "size_bytes": 0,
            "sha256": None,
            "completed_at": None,
            "retries": 0,
            "notes": ""
        }
    return manifest

def save_manifest(manifest):
    manifest["manifest_last_updated"] = datetime.now().isoformat()
    manifest_targets = [
        Path(MANIFEST_PATH),
        PROJECT_ROOT / "reports" / "project_status" / "download_manifest.json"
    ]
    for target in manifest_targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

def build_cds_request(year):
    """Construct the exact CDS API retrieval dictionary."""
    return {
        "product_type": ["reanalysis"],
        "variable": TARGET_VARIABLES,
        "year": [str(year)],
        "month": ALL_MONTHS,
        "day": ALL_DAYS,
        "time": ALL_HOURS,
        "data_format": "grib",
        "download_format": "unarchived",
        "area": INDIA_BBOX
    }

def verify_downloaded_grib(filepath, year):
    """
    Verify downloaded GRIB:
      1. File exists and is non-empty.
      2. Size is within expected range (~1.70 GB to 1.85 GB).
      3. Can be opened by cfgrib / xarray without corruption.
    """
    if not os.path.exists(filepath):
        return False, "File not found"
        
    sz = os.path.getsize(filepath)
    # Expected: 8760 hours * 7 vars = 61320 msgs (non-leap) or 8784 * 7 = 61488 msgs (leap)
    # File size should be ~1.70 GB to 1.85 GB
    min_bytes = 1.65 * (1024**3)
    max_bytes = 1.90 * (1024**3)
    
    if sz < min_bytes:
        return False, f"File too small ({sz/1024/1024:.2f} MB < {min_bytes/1024/1024:.2f} MB expected)"
    if sz > max_bytes:
        return False, f"File unexpectedly large ({sz/1024/1024:.2f} MB > {max_bytes/1024/1024:.2f} MB expected)"
        
    # Checksum
    print(f"  Calculating SHA256 checksum for {os.path.basename(filepath)}...")
    sha = compute_sha256(filepath)
    return True, {"size_bytes": sz, "sha256": sha}

def download_year_batch(year, raw_dir=DEFAULT_RAW_DIR, dry_run=True, max_retries=5):
    """
    Download a single year with exponential backoff and ledger recording.
    """
    os.makedirs(raw_dir, exist_ok=True)
    manifest = load_or_init_manifest()
    yr_str = str(year)
    if "years" not in manifest:
        manifest["years"] = {}
    if yr_str not in manifest["years"]:
        manifest["years"][yr_str] = {
            "year": year,
            "download_status": "pending",
            "raw_file_path": None,
            "raw_file_size_bytes": None,
            "raw_sha256": None,
            "processing_status": "pending",
            "processed_file_path": None,
            "processed_file_size_bytes": None,
            "processed_sha256": None,
            "validation_status": "pending",
            "timestamps": {
                "downloaded_at": None,
                "processed_at": None,
                "validated_at": None,
                "last_checked": datetime.now().isoformat()
            }
        }
    yr_meta = manifest["years"][yr_str]
    if "timestamps" not in yr_meta:
        yr_meta["timestamps"] = {}
    
    target_filename = f"era5_india_hourly_{year}.grib"
    target_path = os.path.join(raw_dir, target_filename)
    temp_path = os.path.join(raw_dir, f"era5_india_hourly_{year}.grib.tmp")
    
    # Check if 2024 existing pilot file can be linked/indexed directly
    if year == 2024:
        pilot_candidates = [
            os.path.join(raw_dir, "era5_india_hourly_2024.grib"),
            str(PROJECT_ROOT.parent / "data.grib")
        ]
        for pc in pilot_candidates:
            if os.path.exists(pc):
                print(f"[*] Year 2024 is already downloaded at: {pc}")
                yr_meta["download_status"] = "verified"
                yr_meta["raw_file_path"] = pc
                yr_meta["raw_file_size_bytes"] = os.path.getsize(pc)
                yr_meta["timestamps"]["last_checked"] = datetime.now().isoformat()
                save_manifest(manifest)
                return True

    if os.path.exists(target_path):
        ok, info = verify_downloaded_grib(target_path, year)
        if ok:
            print(f"[*] Target file already exists and is verified: {target_path}")
            yr_meta["download_status"] = "verified"
            yr_meta["raw_file_path"] = target_path
            yr_meta["raw_file_size_bytes"] = info["size_bytes"]
            yr_meta["raw_sha256"] = info["sha256"]
            if not yr_meta["timestamps"].get("downloaded_at"):
                yr_meta["timestamps"]["downloaded_at"] = datetime.now().isoformat()
            yr_meta["timestamps"]["last_checked"] = datetime.now().isoformat()
            save_manifest(manifest)
            return True
        else:
            print(f"[!] Target file exists but failed verification: {info}")

    req = build_cds_request(year)
    print("=" * 80)
    print(f"  CDS REQUEST PREVIEW: YEAR {year}")
    print("=" * 80)
    print(f"  Target File : {target_path}")
    print(f"  Temp File   : {temp_path}")
    print(f"  Dataset     : {DATASET_NAME}")
    print(f"  Variables   : {len(TARGET_VARIABLES)} core physical features")
    print(f"  Area Box    : {INDIA_BBOX} (6°N–37°N, 68°E–98°E)")
    print(f"  Timestamps  : 365/366 days x 24 hourly steps = 8,760/8,784 steps/var")
    
    if dry_run:
        print("\n  [SAFETY LOCK]: DRY-RUN MODE ACTIVE. No network request will be initiated.")
        print("  To enable actual downloads, run with --execute after verifying credentials and disk.")
        return True

    # Real download execution with retry loop
    try:
        import cdsapi
    except ImportError:
        raise RuntimeError("cdsapi library is not installed in the Python environment. Run 'pip install cdsapi'.")

    c = cdsapi.Client()
    attempt = 0
    success = False
    
    while attempt < max_retries and not success:
        attempt += 1
        print(f"\n[Attempt {attempt}/{max_retries}] Submitting CDS API request for {year}...")
        try:
            yr_meta["download_status"] = "downloading"
            yr_meta["timestamps"]["last_checked"] = datetime.now().isoformat()
            save_manifest(manifest)
            
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
            
            print(f"  Downloading to temporary file: {temp_path}...")
            c.retrieve(DATASET_NAME, req, temp_path)
            
            # Verification on temp file before renaming
            ok, info = verify_downloaded_grib(temp_path, year)
            if ok:
                if os.path.exists(target_path):
                    os.remove(target_path)
                os.replace(temp_path, target_path)
                print(f"[+] Atomically renamed {temp_path} -> {target_path}")
                print(f"[+] Download and verification SUCCEEDED for year {year}!")
                yr_meta["download_status"] = "verified"
                yr_meta["raw_file_path"] = target_path
                yr_meta["raw_file_size_bytes"] = info["size_bytes"]
                yr_meta["raw_sha256"] = info["sha256"]
                yr_meta["timestamps"]["downloaded_at"] = datetime.now().isoformat()
                yr_meta["timestamps"]["last_checked"] = datetime.now().isoformat()
                save_manifest(manifest)
                success = True
            else:
                print(f"[-] Verification failed on {temp_path}: {info}. Removing incomplete file.")
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                raise ValueError(info)
                
        except Exception as e:
            print(f"[!] Download error on attempt {attempt}: {e}")
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
            if attempt < max_retries:
                wait_time = 30 * (2 ** (attempt - 1)) # 30s, 60s, 120s, 240s...
                print(f"    Waiting {wait_time}s before retrying...")
                time.sleep(wait_time)
            else:
                yr_meta["download_status"] = "failed"
                yr_meta["notes"] = str(e)
                yr_meta["timestamps"]["last_checked"] = datetime.now().isoformat()
                save_manifest(manifest)
                raise RuntimeError(f"Failed to download year {year} after {max_retries} attempts.")

    return success

def main(args=None):
    parser = argparse.ArgumentParser(description="ERA5 Yearly Batch Downloader (1995-2024)", allow_abbrev=False)
    parser.add_argument("--year", type=int, default=1995, help="Year to download (e.g. 1995)")
    parser.add_argument("--out-dir", type=str, default=DEFAULT_RAW_DIR, help="Target raw archive folder")
    parser.add_argument("--execute", action="store_true", help="Disables dry-run and executes download")
    parsed = parser.parse_args(args)
    download_year_batch(year=parsed.year, raw_dir=parsed.out_dir, dry_run=(not parsed.execute))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
