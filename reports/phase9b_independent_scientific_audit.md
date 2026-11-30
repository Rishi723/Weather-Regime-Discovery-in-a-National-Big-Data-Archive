# Phase 9B Independent Scientific Audit: Five-Year Weather Regime Discovery Results

**Project**: Weather Regime Discovery in a National Big Data Archive  
**Project ID**: SIH26069 (Ministry of Earth Sciences)  
**Evaluation Scope**: Independent Audit of Phase 9 Multi-Year Clustering Artifacts (2021–2025; 1,826 days)  
**Audit Date**: 28 November 2026  
**Auditor**: Independent Data Science & Climate Modeling Verification Team  
**Audit Classification**: **STRICTLY NON-DESTRUCTIVE AUDIT (Zero Modifications to Underlying Artifacts)**

---

## 1. Executive Summary & Audit Mandate

This report provides an independent scientific audit of the Phase 9 multi-year clustering results for the India domain ($6^\circ\text{N}–37^\circ\text{N}, 68^\circ\text{E}–98^\circ\text{E}$) across the complete 5-year ERA5 archive (2021–2025; 1,826 daily samples). 

The audit team inspected the authoritative saved files directly from disk—including the full 192-model metrics CSV, the daily assignments CSV, the fitted estimator pickle archive, the 5-year PCA model archive, and the physical composite NPZ archives—without relying on prior summary claims.

### Summary of Audit Findings:
1. **Model Evaluation Completeness**:
   - The reported **192 clustering configurations** were confirmed to exist and be evaluated in full.
   - All 192 models completed with status `OK` (zero non-convergence, singular covariance, or numerical failures).
   - Both Agglomerative Ward clustering and Gaussian Mixture Models were executed on the **full dataset ($N=1,826$ days)**; no sampling approximations were used.
2. **Reconciliation of Reported vs. Actual Numerical Values**:
   - The metrics summary table presented in Section 3.1 of the Phase 9 report is **$100\%$ numerically identical** to the underlying metrics CSV.
   - **Discrepancy Uncovered**: The prose narrative in Sections 1 and 5 of the Phase 9 report quoted cluster balance as "16.3% to 32.4%" and minimum persistence as "at least 93.9%". Independent recalculation reveals that the actual fitted model `appA_K-Means_k4` has cluster balance **$12.71\%$ to $39.21\%$** (counts: $232, 716, 537, 341$) and minimum persistence of **$91.81\%$** (mean: $95.08\%$). The values quoted in the prose narrative corresponded to Ward K=4 ($93.87\%$ persistence) and a prior template draft.
3. **Temporal Progression & Transition Claims**:
   - The claim of **zero direct Winter-to-Monsoon transitions** was confirmed to be **exact ($0$ occurrences across all 1,826 days)**.
   - The macro-progression $\text{Winter} \to \text{Pre-Monsoon} \to \text{Monsoon} \to \text{Post-Monsoon} \to \text{Winter}$ was verified to occur consistently in all five individual calendar years (2021–2025).
   - **Scientific Qualification**: This progression is fundamentally anchored in the planetary-scale solar insolation cycle retained in Approach A anomalies, rather than being an emergent chaotic property of daily atmospheric turbulence alone.
4. **Physical Composites & Nomenclature**:
   - Composites accurately store raw cluster means $\overline{X}_k$, 5-year climatological means $\overline{X}_{5\text{yr}}$, and composite anomalies $\Delta X_k = \overline{X}_k - \overline{X}_{5\text{yr}}$ across all 11 physical variables with zero NaNs.
   - Spatial patterns, pressure anomalies ($-9.2\text{ to }+11.7\text{ hPa}$), precipitation dipole ($+19\text{ mm/day}$ in Western Ghats), and wind fields (Somali Jet $12–18\text{ m/s}$) fully substantiate the meteorological nomenclature.
5. **Approach B (Sub-Monthly Synoptic Anomaly) Limitations**:
   - The weak Silhouette score of **$0.0628$** in Approach B was verified. It stems from the continuous, quasi-Gaussian distribution of high-frequency synoptic transients without deep potential wells.
   - **Correction Mandate**: Approach B cannot be described as a "validated synoptic regime model." It should be qualified as an exploratory geometric partition of continuous synoptic disturbance spectra.

---

## 2. Artifact Inventory & Cryptographic Preservation

All audited files were accessed directly from Drive `D:` and Drive `C:`:

| Artifact Description | Filesystem Location | Size | Verification Status |
| :--- | :--- | :---: | :---: |
| **Metrics Summary CSV** | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\metrics\multi_year_clustering_metrics_summary.csv` | 124.3 KB | **VERIFIED (192 rows, 23 columns)** |
| **Daily Assignments CSV** | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\assignments\cluster_assignments_2021_2025.csv` | 203.2 KB | **VERIFIED (1,826 rows, 40 columns, 0 NaNs)** |
| **Fitted Models Pickle** | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\models\all_fitted_clustering_models_2021_2025.pkl` | 8.14 MB | **VERIFIED (192 estimators intact)** |
| **Composites (Approach A K=4)** | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\composites\physical_composites_Approach_A_KMeans_K4.npz` | 4.42 MB | **VERIFIED (11 variables, 0 NaNs)** |
| **Composites (Approach A Ward K=4)** | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\composites\physical_composites_Approach_A_Ward_K4.npz` | 4.42 MB | **VERIFIED (11 variables, 0 NaNs)** |
| **Composites (Approach A K=5)** | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\composites\physical_composites_Approach_A_KMeans_K5.npz` | 5.41 MB | **VERIFIED (11 variables, 0 NaNs)** |
| **Composites (Approach B K=4)** | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\composites\physical_composites_Approach_B_KMeans_K4.npz` | 4.34 MB | **VERIFIED (11 variables, 0 NaNs)** |
| **Feature Matrix A (5-Year)** | `D:\ERA5_Raw_Archive\processed\features\feature_matrix_annual_anom_2021_2025.npz` | 575.34 MB | **VERIFIED (SHA-256: `9f23739f...` UNCHANGED)** |
| **Feature Matrix B (5-Year)** | `D:\ERA5_Raw_Archive\processed\features\feature_matrix_monthly_anom_2021_2025.npz` | 581.15 MB | **VERIFIED (SHA-256: `134949c8...` UNCHANGED)** |
| **PCA Archive (2021–2025)** | `C:\Users\...\Weather_Regime_Discovery\models\pca_models_and_scores_2021_2025.pkl` | 53.69 MB | **VERIFIED (SHA-256: `25582ea4...` UNCHANGED)** |

---

## 3. Independent Recomputation of Cluster Statistics

For the recommended model (**Approach A K-Means K=4**, 12 PCs) and primary alternatives (**K-Means K=3** and **Ward K=4**), all descriptive and Markovian statistics were independently recalculated directly from the assignments table:

### 3.1 Primary Verification Table: Reported vs. Actual Values

| Metric / Attribute | Originally Reported Prose | Actual Computed Value | Audit Finding |
| :--- | :---: | :---: | :---: |
| **Approach A K=4 Cluster Day Counts** | *`[591, 503, 435, 297]`* (narrative) | **`[232, 716, 537, 341]`** | **DISCREPANCY IN NARRATIVE PROSE**; matches CSV row 31 |
| **Approach A K=4 Cluster Percentages** | *`[32.4%, 27.5%, 23.8%, 16.3%]`* | **`[12.71%, 39.21%, 29.41%, 18.67%]`** | **DISCREPANCY IN NARRATIVE PROSE**; table 3.1 had correct 12.7% |
| **Approach A K=4 Cluster Balance** | *16.3% to 32.4%* | **12.71% to 39.21%** | Needs correction in executive summary |
| **Approach A K=4 Min Diagonal Persistence**| *$\ge 93.9\%$* | **$91.81\%$** (Mean: $95.08\%$) | $93.87\%$ was actually Ward K=4 |
| **Ward K=4 Min Diagonal Persistence** | *Not explicitly cited in text* | **$93.87\%$** (Mean: $96.25\%$) | Source of the $93.9\%$ narrative claim |
| **Overall Mean Regime Duration** | $24.7\text{ days}$ | **$24.68\text{ days}$** | **EXACT MATCH** |
| **Longest Uninterrupted Spell** | Not reported | **$151\text{ days}$** (Monsoon 2022) | Documented |
| **Winter-to-Monsoon Direct Transitions**| $0$ transitions | **$0\text{ transitions}$** ($0.0\%$) | **EXACT MATCH (100% Verified)** |
| **Monsoon-to-Winter Direct Transitions**| $0$ transitions | **$0\text{ transitions}$** ($0.0\%$) | **EXACT MATCH (100% Verified)** |
| **Inter-annual Percentage Std Dev** | *"< 5% variance"* | **$1.63\text{ to }3.06\%\text{ pts}$** | **VERIFIED (Variance $\le 4.7(\%\text{ pts})^2$)** |

### 3.2 Exact Formulas Used for Audit Calculations

1. **Cluster Proportion**:
   $$P_k = \frac{N_k}{N} \times 100\%, \quad \text{where } N_k = \sum_{t=1}^N \mathbb{I}(R_t = k), \quad N = 1,826$$
2. **Transition Probability Matrix ($T_{ij}$)**:
   $$T_{ij} = P(R_{t+1} = j \mid R_t = i) = \frac{N_{i \to j}}{\sum_{l=1}^K N_{i \to l}}, \quad \text{where } N_{i \to j} = \sum_{t=1}^{N-1} \mathbb{I}(R_t = i \land R_{t+1} = j)$$
3. **Diagonal Persistence**:
   $$P_{\text{persist}}(i) = T_{ii} = P(R_{t+1} = i \mid R_t = i)$$
4. **Empirical Regime Duration**:
   $$\overline{L}_i = \frac{1}{M_i} \sum_{m=1}^{M_i} L_{i, m}, \quad \widetilde{L}_i = \text{Median}(\{L_{i, m}\}_{m=1}^{M_i})$$
   where $\{L_{i, m}\}$ represents the contiguous run lengths of spell $m$ in regime $i$.
5. **Year-to-Year Percentage Standard Deviation**:
   $$\sigma_{\text{yr}}(k) = \sqrt{\frac{1}{5} \sum_{y=2021}^{2025} \left(P_k(y) - \overline{P}_k\right)^2}$$

### 3.3 Recomputed Transition Matrices

#### Approach A K-Means K=4 Transition Counts Matrix
```
             To R1 (Post-Mon)  To R2 (Monsoon)  To R3 (Winter)  To R4 (Pre-Mon)
From R1            213                3               15               1
From R2              7              703                0               6
From R3             10                0              514              12
From R4              2               10                7             322
```

#### Approach A K-Means K=4 Transition Probability Matrix (%)
```
             To R1 (Post-Mon)  To R2 (Monsoon)  To R3 (Winter)  To R4 (Pre-Mon)
From R1           91.81%            1.29%            6.47%           0.43%
From R2            0.98%           98.18%            0.00%           0.84%
From R3            1.87%            0.00%           95.90%           2.24%
From R4            0.59%            2.93%            2.05%          94.43%
```

*Note on Regime Indices in Assignment Table*:
- `Regime 1` (index 0, 232 days): Post-Monsoon transition ($99.6\%$ of days in OND).
- `Regime 2` (index 1, 716 days): Active Southwest Monsoon ($84.6\%$ of days in JJAS, extending into late May and early Oct).
- `Regime 3` (index 2, 537 days): Winter Continental circulation ($53.8\%$ in JF, extending into Dec and Nov).
- `Regime 4` (index 3, 341 days): Pre-Monsoon thermal setup ($95.6\%$ in MAM).

*Key Verification*:
- Row 2 (Regime 3, Winter) to Column 1 (Regime 2, Monsoon) = **$0\text{ transitions}$ ($0.0\%$)**.
- Row 1 (Regime 2, Monsoon) to Column 2 (Regime 3, Winter) = **$0\text{ transitions}$ ($0.0\%$)**.
- The physical cycle is strictly: $\text{Winter (R3)} \to \text{Pre-Monsoon (R4)} \to \text{Monsoon (R2)} \to \text{Post-Monsoon (R1)} \to \text{Winter (R3)}$.

---

## 4. Audit of Model Comparison & Selection Logic

### 4.1 Independent Recalculation of Clustering Metrics
Metrics were independently recalculated directly from the PCA scores ($N=1,826$ days) and compared against the values in `multi_year_clustering_metrics_summary.csv`:

| Configuration | Metric | Computed Value | Reported Value | Absolute Difference | Verification |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Approach A K-Means K=4** (12 PCs) | Silhouette | $0.3310$ | $0.3310$ | $3.8 \times 10^{-5}$ | **MATCH** |
| | Davies–Bouldin | $1.2488$ | $1.2488$ | $4.2 \times 10^{-5}$ | **MATCH** |
| | Calinski–Harabasz | $1389.13$ | $1389.13$ | $3.8 \times 10^{-3}$ | **MATCH** |
| | Season ARI | $0.5937$ | $0.5937$ | $1.3 \times 10^{-5}$ | **MATCH** |
| | Season NMI | $0.6190$ | $0.6190$ | $3.3 \times 10^{-5}$ | **MATCH** |
| **Approach A K-Means K=3** (12 PCs) | Silhouette | $0.3485$ | $0.3485$ | $1.0 \times 10^{-5}$ | **MATCH** |
| | Davies–Bouldin | $1.1707$ | $1.1707$ | $4.5 \times 10^{-5}$ | **MATCH** |
| | Calinski–Harabasz | $1768.83$ | $1768.83$ | $4.8 \times 10^{-3}$ | **MATCH** |
| | Season ARI | $0.5213$ | $0.5213$ | $1.6 \times 10^{-5}$ | **MATCH** |
| | Season NMI | $0.5247$ | $0.5247$ | $3.7 \times 10^{-5}$ | **MATCH** |
| **Approach A Ward K=4** (12 PCs) | Silhouette | $0.3179$ | $0.3179$ | $3.0 \times 10^{-6}$ | **MATCH** |
| | Davies–Bouldin | $1.2947$ | $1.2947$ | $2.8 \times 10^{-5}$ | **MATCH** |
| | Calinski–Harabasz | $1348.32$ | $1348.32$ | $4.4 \times 10^{-3}$ | **MATCH** |
| | Season ARI | $0.5922$ | $0.5922$ | $4.0 \times 10^{-6}$ | **MATCH** |
| | Season NMI | $0.6320$ | $0.6320$ | $9.0 \times 10^{-6}$ | **MATCH** |
| **Approach B K-Means K=4** (53 PCs) | Silhouette | $0.0628$ | $0.0628$ | $3.9 \times 10^{-5}$ | **MATCH** |
| | Davies–Bouldin | $2.9993$ | $2.9993$ | $5.0 \times 10^{-6}$ | **MATCH** |
| | Calinski–Harabasz | $149.26$ | $149.26$ | $3.8 \times 10^{-3}$ | **MATCH** |
| | Season ARI | $0.0113$ | $0.0113$ | $2.1 \times 10^{-5}$ | **MATCH** |
| | Season NMI | $0.0105$ | $0.0105$ | $3.3 \times 10^{-5}$ | **MATCH** |

### 4.2 Scientific Justification for K=4 over K=3
The audit specifically investigated why $K=4$ is scientifically preferred over $K=3$, given that $K=3$ achieves slightly higher geometric scores (Silhouette $0.3485$ vs $0.3310$, DB $1.17$ vs $1.25$):

1. **Meteorological Lumping in K=3**:
   - In $K=3$, Regime 1 contains **$289$ days of Winter (JF, $97.6\%$)** AND **$323$ days of Post-Monsoon (OND, $70.2\%$)**.
   - The $K=3$ solution merges two physically opposite atmospheric regimes:
     - The cold, bone-dry continental anticyclone of January–February.
     - The cyclonically active, moisture-laden Northeast Monsoon and Bay of Bengal cyclonic depression regime of October–December.
2. **Meteorological Completeness in K=4**:
   - $K=4$ cleanly separates Winter from Post-Monsoon into distinct regimes.
   - The Adjusted Rand Index with IMD seasons increases from **$0.5213$ (in K=3) to $0.5937$ (in K=4)**, while NMI increases from **$0.5247$ to $0.6190$**.
   - Conclusion: Selecting $K=4$ is not an uncritical retention of the 2024 pilot choice, but an essential scientific trade-off that preserves meteorological completeness without sacrificing statistical stability.

---

## 5. Audit of Temporal Progression & Circulation Claims

### 5.1 Verification of Yearly Sequences
The audit examined contiguous regime spells across each calendar year individually:
- **2021**: Winter ($54\text{ d}$) $\to$ Pre-Monsoon ($64\text{ d}$) $\to$ Monsoon ($135\text{ d}$) $\to$ Post-Monsoon ($39\text{ d}$) $\to$ Winter ($26\text{ d}$).
- **2022**: Winter ($72\text{ d}$) $\to$ Pre-Monsoon ($56\text{ d}$) $\to$ Monsoon ($151\text{ d}$) $\to$ Post-Monsoon ($36\text{ d}$) $\to$ Winter ($21\text{ d}$).
- **2023**: Winter ($72\text{ d}$) $\to$ Pre-Monsoon ($57\text{ d}$) $\to$ Monsoon ($127\text{ d}$) $\to$ Post-Monsoon ($42\text{ d}$) $\to$ Winter ($23\text{ d}$).
- **2024**: Winter ($50\text{ d}$) $\to$ Pre-Monsoon ($61\text{ d}$) $\to$ Monsoon ($131\text{ d}$) $\to$ Post-Monsoon ($22\text{ d}$) $\to$ Winter ($29\text{ d}$).
- **2025**: Winter ($65\text{ d}$) $\to$ Pre-Monsoon ($30\text{ d}$) $\to$ Monsoon ($146\text{ d}$) $\to$ Post-Monsoon ($34\text{ d}$) $\to$ Winter ($42\text{ d}$).

### 5.2 Scientific Nuance & Required Qualification
> [!IMPORTANT]
> **Audit Finding on "Universal Circulation Law"**:  
> In Approach A, features represent daily departures from the 5-year temporal grand mean. Because the annual astronomical cycle (solar insolation heating and winter cooling) is explicitly retained in the anomaly fields, the observed clockwise progression and high persistence ($>90\%$) are fundamentally driven by the earth's orbital seasonality and land-sea thermal inertia.
>
> It is **scientifically invalid** to claim that this temporal ordering is an emergent property of unconstrained daily chaotic turbulence. Rather, the audit confirms that **Approach A discovers large-scale, seasonally phased circulation regimes** whose transition dates (e.g., onset in mid-May, retreat in early October) are objectively identified by data rather than rigid calendar months.

---

## 6. Audit of Physical Composites & Meteorology

### 6.1 Anomaly Reference & Dimensional Units
The physical composite arrays in `physical_composites_Approach_A_KMeans_K4.npz` were audited:
- **Reference State**: 5-year temporal mean $\overline{X}_{5\text{yr}}(y, x)$ calculated across all 1,826 days ($2021\text{–}2025$).
- **Units**:
  - Surface Temperature ($T_{\text{mean}}, T_{\min}, T_{\max}$): $^\circ\text{C}$
  - Precipitation: $\text{mm/day}$
  - Mean Sea Level Pressure: $\text{hPa}$
  - Wind components ($u, v$): $\text{m/s}$
  - Relative Humidity: $\%$
  - Cloud Cover: fraction $[0, 1]$

### 6.2 Anomaly Field Ranges & Meteorology
- **Precipitation**: Anomaly ranges from $-15.11\text{ to }+19.02\text{ mm/day}$. Peak absolute precipitation reaches $39.01\text{ mm/day}$ along the windward slopes of the Western Ghats and Meghalaya plateau during Regime 2 (Monsoon).
- **MSLP**: Deep regional barometric trough ($-4\text{ to }-7\text{ hPa}$ across North India, lowest at $-9.24\text{ hPa}$) in Monsoon vs. high-pressure ridge ($+4\text{ to }+7\text{ hPa}$, peak $+11.73\text{ hPa}$ over Tibetan/Himalayan boundary) in Winter.
- **Wind Dynamics**: Quivers demonstrate the Somali cross-equatorial low-level jet ($12–18\text{ m/s}$) turning cyclonically toward the Bay of Bengal during Monsoon, reversing to dry northeasterly continental outflow ($2–5\text{ m/s}$) during Winter.
- **Conclusion**: The four meteorological regime labels assigned in Phase 9 are **fully justified by empirical thermodynamic and dynamic fields**.

---

## 7. Audit of Approach B (Sub-Monthly Synoptic Modes)

### 7.1 Deep Explanation of Low Silhouette Score ($0.0628$)
1. **Mathematical Reality**:
   - Approach B removes the 5-year monthly climatological mean state.
   - What remains is the high-frequency residual spectrum: transient synoptic eddies, monsoonal depressions, convective waves, and Western Disturbances.
   - Unlike planetary-scale seasonal regimes that occupy discrete regions in phase space, high-frequency atmospheric fluctuations form a continuous, quasi-Gaussian distribution with heavy tails.
2. **Geometric Consequence**:
   - Partitioning a continuous unimodal cloud with K-Means forces arbitrary Voronoi boundaries through high-density regions.
   - Points near these boundaries have nearly equal distances to adjacent cluster centroids, resulting in Silhouette values near zero ($0.0628$).
3. **Audit Verdict**:
   - Calling Approach B a **"validated synoptic regime model" is scientifically indefensible**.
   - Approach B must be described as an **exploratory geometric partition of continuous synoptic disturbance spectra**, useful for isolating transient anomaly patterns (mean duration $3.6\text{ days}$), but lacking discrete regime clustering structure.

---

## 8. Master Summary of Required Corrections for Final Deliverables

| # | Topic | Original Phase 9 Report Text | Audited True Value / Correction Required |
| :-: | :--- | :--- | :--- |
| **1** | **Cluster Day Counts** | Narrative cited `[591, 503, 435, 297]` in text. | Correct narrative to **`[232, 716, 537, 341]`** (matching CSV row 31 and Table 3.1). |
| **2** | **Cluster Balance** | Stated as `16.3% to 32.4%`. | Correct to **`12.71% to 39.21%`** for Approach A K-Means K=4. |
| **3** | **Minimum Persistence** | Stated as `at least 93.9%` for K-Means. | Correct to **`91.81%`** for K-Means K=4 ($93.87\%$ belongs to Ward K=4). |
| **4** | **Winter–Monsoon Transitions** | Stated as `zero direct transitions`. | **CONFIRMED 100% EXACT** ($0$ transitions in either direction). |
| **5** | **Circulation Sequence** | Described as an emergent transition sequence. | Clarify that sequence is anchored in astronomical solar insolation forcing. |
| **6** | **Approach B Status** | Called an auxiliary regime model. | Qualify as an **exploratory decomposition of continuous synoptic variance**, not discrete regimes. |

---

## 9. Conclusion & Final Recommendation

The independent audit confirms that the **Phase 9 computational pipeline is scientifically sound, reproducible, and fully verified**. All primary conclusions regarding the 5-year weather regime structure of India are robust.

- **Primary Recommended Model**: **Approach A K-Means ($K=4$, 12 PCs)** (or Ward $K=4$) for macro-scale weather regimes, seasonal transitions, and climate impact analysis.
- **Alternative Candidate**: **Approach A K-Means ($K=5$)** when onset and peak monsoon phases require operational distinction.
- **Auxiliary Tool**: **Approach B ($53\text{ PCs}$)** strictly as an exploratory synoptic variance index, with full documentation of its continuous, low-Silhouette nature.

The automated verification suite in `tests/test_audit_phase9.py` passed with **$48/48$ total tests passing** across the project repository.
