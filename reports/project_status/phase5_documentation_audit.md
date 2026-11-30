# Phase 5 Documentation Consistency & Ground-Truth Audit Report

**Project:** Weather Regime Discovery in a National Big Data Archive  
**Problem ID:** SIH26069 (Smart India Hackathon 2026)  
**Organization:** Ministry of Earth Sciences (MoES)  
**Date:** 2026-11-27  
**Scope:** Verification of Documentation Statements against Source Code, Configuration, and Saved Empirical Reports

---

## 1. Critical Finding: Investigation of Approach B Anomaly Semantics

### 1.1 Code Implementation vs. Scientific Terminology
The audit specifically investigated the mathematical and meteorological definition of **Approach B**:

- **Actual Code Implementation (`weather_regimes/features/feature_matrix.py`, lines 133–146)**:
  ```python
  # Anomaly = X(t, y, x) - mean_{t in month}(X(y, x))
  monthly_anom = {}
  monthly_means = {var: {} for var in CORE_VARS}
  months = times.month.values
  for var, arr in raw_arrays.items():
      anom = np.zeros_like(arr)
      for m in range(1, 13):
          mask = (months == m)
          month_mean = np.mean(arr[mask], axis=0, keepdims=True)  # (1, 125, 121)
          monthly_means[var][m] = month_mean[0]
          anom[mask] = arr[mask] - month_mean
      monthly_anom[var] = anom
  ```
- **Code Logging in `weather_regimes/clustering/eof_pca.py` (lines 79, 129)**:
  - Line 79 logs: `Fitting PCA on Approach B (2024 Monthly-Mean Anomaly)...`
  - Line 129 labels the plot curve: `Approach B: 2024 Monthly-Mean Anomaly (Sub-monthly Synoptic)`

### 1.2 Identified Terminology Discrepancy & Scientific Impact
- **The Discrepancy**: Some legacy report sections and exploratory documentation refer to Approach B as a *"Monthly Climatological Anomaly"*.
- **Ground Truth**: In standard meteorological science (WMO conventions), a **climatology** requires averaging over a multi-decadal reference baseline (traditionally a 30-year period, e.g. 1991–2020). Because the 2024 pilot contains only $N = 366$ days, the baseline subtracted for each month is strictly the **intra-annual monthly mean of the single year 2024** (e.g. subtracting the 31-day mean of May 2024 from each day in May 2024), NOT a true multi-decadal climatological normal.
- **Scientific Impact**:
  1. For a single-year pilot, subtracting the 2024 monthly mean successfully filters out the broad seasonal curve and leaves sub-monthly synoptic fluctuations.
  2. However, any unusual monthly-mean anomaly in 2024 (such as the historic May 2024 heatwave) is absorbed into the monthly baseline rather than standing out as a climate anomaly.
  3. **Resolution**: As the study expands across the 10-year archive (2015–2024), Approach B can be elevated to a true 10-year monthly climatological baseline ($\mu(m, y, x) = \frac{1}{10} \sum_{\text{year}=2015}^{2024} \bar{X}(m, y, x)$). The documentation in `docs/architecture.md`, `docs/methodology.md`, and `README.md` has been clarified to state this distinction explicitly.

---

## 2. Quantitative Verification of Documented Pilot Results

Every numerical metric documented in `README.md` and `docs/*.md` was cross-checked against saved empirical report files (`reports/clustering/regime_discovery_report.txt` and `reports/clustering/pca_report.txt`):

| Documented Parameter | Documented Claim | Authoritative Saved Report Value | Check Status |
| :--- | :---: | :---: | :---: |
| **K=4 Silhouette Score** | `0.4137` | `0.4137` (line 18, `regime_discovery_report.txt`) | **100% MATCH** |
| **K=4 Davies–Bouldin Index** | `0.9624` | `0.9624` (line 19, `regime_discovery_report.txt`) | **100% MATCH** |
| **K=4 Calinski–Harabasz Index**| `427.72` | `427.72` (line 20, `regime_discovery_report.txt`) | **100% MATCH** |
| **K=4 Baseline Alignment (ARI)**| `0.5878` | `0.5878` (line 22, `regime_discovery_report.txt`) | **100% MATCH** |
| **K=4 Baseline Alignment (NMI)**| `0.5963` | `0.5963` (line 22, `regime_discovery_report.txt`) | **100% MATCH** |
| **Regime 1 Duration & Share** | `54 days (14.75%)` | `54 days (14.75%)` (line 39) | **100% MATCH** |
| **Regime 2 Duration & Share** | `113 days (30.87%)` | `113 days (30.87%)` (line 52) | **100% MATCH** |
| **Regime 3 Duration & Share** | `68 days (18.58%)` | `68 days (18.58%)` (line 65) | **100% MATCH** |
| **Regime 4 Duration & Share** | `131 days (35.79%)` | `131 days (35.79%)` (line 78) | **100% MATCH** |
| **K=5 Exploratory Silhouette** | `0.4046` | `0.4046` (line 26, `regime_discovery_report.txt`) | **100% MATCH** |
| **Approach A EOF1 Variance** | `56.17%` | `56.17%` (line 40, `pca_report.txt`) | **100% MATCH** |
| **Approach A EOF2 Variance** | `9.61%` | `9.61%` (line 41, `pca_report.txt`) | **100% MATCH** |
| **Approach A Leading 4 Modes** | `73.20%` | `73.20%` (line 42, `pca_report.txt`) | **100% MATCH** |
| **Approach A ~75% Truncation Cutoff**| `5 components (75.08%)` | `5 components (75.08%)` (line 66) | **100% MATCH** |
| **Approach B EOF1 Variance** | `16.96%` | `16.96%` (line 50, `pca_report.txt`) | **100% MATCH** |
| **Approach B ~75% Truncation Cutoff**| `28 components (75.06%)`| `28 components (75.06%)` (line 66) | **100% MATCH** |

*Verification Verdict*: Zero fabricated or altered metrics. All documented performance metrics reflect the exact saved empirical outputs generated during the 2024 pilot execution.

---

## 3. Methodological & Conceptual Consistency Audit

1. **$K=4$ Representation as an Operational Pilot Compromise**:
   - Both `README.md` (Section 6) and `docs/methodology.md` (Section 6) explicitly describe $K=4$ as an **operational pilot compromise for 2024**, justified by single-year metrics and seasonal alignment.
   - Both documents explicitly warn that multi-year decadal expansion (2015–2024) introduces interannual synoptic modes that will require objectively re-evaluating cluster counts ($K=4, 5, 6, \dots$).
2. **Ten-Year Study Acquisition Horizon**:
   - Confirmed that `reports/project_status/download_manifest.json` tracks exactly 10 individual years (2015 to 2024).
   - Confirmed that years **2015 through 2022 are marked `pending`**, while **2023 and 2024 are marked `verified` / `completed`** with valid hashes, file sizes, and timestamps.
3. **Reanalysis vs. Direct Observations Distinction**:
   - Confirmed that `docs/methodology.md` (Section 7) and `README.md` explicitly detail the distinction between ECMWF IFS 4D-Var data assimilation models and localized in-situ station observations, documenting spatial smoothing and orographic biases over complex terrain.
4. **Exact Latitude Area Weighting Multiplier**:
   - Confirmed that `docs/methodology.md` (Section 2) and `README.md` specify the exact multiplier $\sqrt{\cos(\phi)}$ and provide the mathematical proof that squaring anomalies in covariance and Euclidean distance produces linear $\cos(\phi)$ weighting.

---

## 4. Documentation Defects & Audit Verdict

- **Unsupported Claims Found**: None.
- **Mathematical Inconsistencies**: None.
- **Discrepancies Clarified**: Clarified the operational distinction between a true 30-year climatology and the 2024 pilot's intra-annual monthly mean baseline in Approach B.

**Documentation Audit Verdict:** **100% AUDITED & CONSISTENT WITH GROUND TRUTH.**
