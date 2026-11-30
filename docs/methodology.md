# Scientific Methodology & Mathematical Formulations

**Project:** Weather Regime Discovery in a National Big Data Archive  
**Problem ID:** SIH26069 (Smart India Hackathon 2026)  
**Organization:** Ministry of Earth Sciences (MoES)

---

## 1. Thermodynamic Calculations & Conversions

### 1.1 Relative Humidity (August–Roche–Magnus Formulation)
ERA5 archives surface temperature ($T$) and surface dewpoint temperature ($T_d$) in Kelvin. Saturation vapour pressure ($e_s$) and actual vapour pressure ($e$) are derived using the August–Roche–Magnus approximation (Alduchov and Eskridge, 1996):

$$e_s(T) = 6.112 \times \exp\left(\frac{17.67 \times (T - 273.15)}{(T - 273.15) + 243.5}\right) \quad [\text{hPa}]$$

$$e(T_d) = 6.112 \times \exp\left(\frac{17.67 \times (T_d - 273.15)}{(T_d - 273.15) + 243.5}\right) \quad [\text{hPa}]$$

Relative humidity ($RH$) is computed hourly as the percentage ratio:
$$RH = \min\left(100.0, \, \max\left(0.0, \, 100.0 \times \frac{e(T_d)}{e_s(T)}\right)\right) \quad [\%]$$

*Implementation Guarantee*: The pipeline uses constants $a = 17.67$ and $b = 243.5$ with strict physical clamping to $[0.0, 100.0]\%$. Buck (1981) or other alternatives are not substituted to maintain numerical consistency with the validated 2024 pilot.

### 1.2 Daily Precipitation Aggregation & Log-Transformation
ERA5 total precipitation (`tp`) represents accumulated liquid and frozen water in metres from the start of the forecast step. For each UTC calendar day $d$, the 24 individual 1-hour accumulation intervals are summed and scaled to millimetres:
$$P_{\text{daily}}(d, y, x) = 1000.0 \times \sum_{h=0}^{23} \text{tp}(d, h, y, x) \quad [\text{mm/day}]$$

Because tropical precipitation is heavily right-skewed and zero-inflated (monsoon convective bursts exceeding $200\text{ mm/day}$ against dry winter conditions with $0\text{ mm/day}$), raw precipitation would dominate PCA variance. To normalize the distribution while preserving zero values, a $\ln(1+P)$ transformation is applied:
$$\tilde{P}(d, y, x) = \ln\left(1.0 + P_{\text{daily}}(d, y, x)\right)$$

---

## 2. Spatial Area Weighting

### 2.1 Mathematical Derivation of $\sqrt{\cos(\phi)}$ Weighting
On a regular latitude-longitude grid ($\Delta \phi = \Delta \lambda = 0.25^\circ$), meridians converge towards the poles. The physical area represented by a grid cell centered at latitude $\phi$ is:
$$\mathrm{d}A(\phi) = R^2 \cos(\phi) \, \mathrm{d}\phi \, \mathrm{d}\lambda \propto \cos(\phi)$$

In unsupervised learning, we require that each spatial grid cell contributes to the total variance, empirical covariance, and Euclidean clustering distances strictly in proportion to its physical geographic area $\cos(\phi)$.

#### Case A: Covariance Matrix & SVD / PCA
The spatial covariance matrix $C$ between grid points $j$ and $k$ is computed from the centered data matrix $X$ ($N \times M$, where $N = \text{days}, M = \text{features}$):
$$C_{jk} = \frac{1}{N} \sum_{t=1}^N X_{tj} X_{tk} = \frac{1}{N} (X^T X)_{jk}$$

If an area weight multiplier $w(\phi)$ is applied directly to the feature vector prior to SVD such that $X_{tj} = w(\phi_j) A_{tj}$ (where $A$ is the standardized anomaly), the diagonal elements (grid-point variance) become:
$$C_{jj} = \frac{1}{N} \sum_{t=1}^N \left(w(\phi_j) A_{tj}\right)^2 = w^2(\phi_j) \cdot \frac{1}{N} \sum_{t=1}^N A_{tj}^2 = w^2(\phi_j) \cdot \sigma_j^2$$

To ensure that the variance contribution scales linearly with geographical area $\cos(\phi)$, we require:
$$w^2(\phi) = \cos(\phi) \quad \Longrightarrow \quad \mathbf{w(\phi) = \sqrt{\cos(\phi)}}$$

#### Case B: Euclidean Squared Distance in $K$-Means Clustering
The squared Euclidean distance between two daily atmospheric states $t_1$ and $t_2$ across $M$ spatial points is:
$$d^2(t_1, t_2) = \sum_{j=1}^M \left(X_{t_1 j} - X_{t_2 j}\right)^2 = \sum_{j=1}^M w^2(\phi_j) \left(A_{t_1 j} - A_{t_2 j}\right)^2$$
Substituting $w(\phi_j) = \sqrt{\cos(\phi_j)}$:
$$d^2(t_1, t_2) = \sum_{j=1}^M \cos(\phi_j) \left(A_{t_1 j} - A_{t_2 j}\right)^2$$
The spatial distance metric becomes an area-integrated squared error.

*Critical Warning*: Substituting $\cos(\phi)$ as the multiplier would produce an erroneous $\cos^2(\phi)$ weighting upon squaring. The implementation strictly enforces `np.sqrt(np.cos(np.radians(latitudes)))`.

---

## 3. Anomaly Formulations & Multi-Variate Standardization

### 3.1 Approach A: Annual Temporal Mean Anomaly (Retains Seasonal Cycle)
Approach A defines anomalies relative to the grid-point temporal mean over the entire observation year:
$$\mu_{\text{annual}}(y, x) = \frac{1}{N} \sum_{t=1}^N X(t, y, x)$$
$$X'_{\text{annual}}(t, y, x) = X(t, y, x) - \mu_{\text{annual}}(y, x)$$

- **Physical Signal Retained**: Captures both large-scale planetary seasonal transitions (monsoon onset/withdrawal, winter cooling, summer heat) and synoptic weather variations.

### 3.2 Approach B: Monthly Climatological Mean Anomaly (Sub-Monthly Synoptic)
Approach B subtracts the background monthly mean for each calendar month $m \in \{1, \dots, 12\}$:
$$\mu_{\text{monthly}}(m, y, x) = \frac{1}{N_m} \sum_{t \in m} X(t, y, x)$$
$$X'_{\text{monthly}}(t, y, x) = X(t, y, x) - \mu_{\text{monthly}}(\text{month}(t), y, x)$$

- **Physical Signal Retained**: Removes the broad astronomical seasonal cycle, isolating intra-seasonal synoptic disturbances (monsoon active/break cycles, Western Disturbances, cyclonic vortices).

### 3.3 Multi-Variate Dimensionless Standardization
Because the 6 core variables have vastly different physical units ($^\circ\text{C}, \%, \text{mm}, \text{m/s}, \text{hPa}$), variables with large numerical ranges (e.g. MSLP in Pa or RH in %) would artificially dominate the covariance structure.

To place all variables on an equal dimensionless footing, each anomaly field is divided by its domain-wide standard deviation $\sigma_v$ across all space-time points:
$$\sigma_v = \sqrt{\frac{1}{N \cdot N_{\text{lat}} \cdot N_{\text{lon}}} \sum_{t=1}^N \sum_{y=1}^{N_{\text{lat}}} \sum_{x=1}^{N_{\text{lon}}} \left(X'_v(t, y, x)\right)^2}$$
$$\tilde{X}_v(t, y, x) = \frac{X'_v(t, y, x)}{\sigma_v}$$

The final area-weighted feature block for variable $v$ is:
$$B_v(t, y, x) = \tilde{X}_v(t, y, x) \times \sqrt{\cos(\phi_y)}$$
Each block is flattened into a $(N_{\text{days}}, 15125)$ array and concatenated horizontally across the 6 core variables:
$$X \in \mathbb{R}^{N_{\text{days}} \times 90,750}$$

---

## 4. Dimensionality Reduction: Empirical Orthogonal Functions (EOF/PCA)

### 4.1 Dual SVD Formulation
With $N = 366$ days and $M = 90,750$ spatial features, direct diagonalization of the $M \times M$ spatial covariance matrix is computationally prohibitive ($M^2 \approx 8.2 \times 10^9$ elements). 

The pipeline uses Singular Value Decomposition (SVD) on the standardized observation matrix:
$$X = U \Sigma V^T$$
- $U \in \mathbb{R}^{N \times N}$: Left singular vectors (temporal principal component scores, scaled by singular values).
- $\Sigma \in \mathbb{R}^{N \times N}$: Diagonal matrix of singular values $\lambda_k = \sigma_k^2 / (N - 1)$.
- $V \in \mathbb{R}^{M \times N}$: Right singular vectors (spatial EOF loading patterns).

### 4.2 North's Rule of Thumb for Eigenvalue Sampling Uncertainty
According to North et al. (1982), the statistical uncertainty $\Delta \lambda_k$ of an estimated eigenvalue $\lambda_k$ due to finite temporal sampling is:
$$\Delta \lambda_k = \lambda_k \sqrt{\frac{2}{N_{\text{eff}}}}$$

Because daily atmospheric states exhibit a synoptic autocorrelation timescale of approximately $3\text{ days}$, the effective number of independent temporal samples in a single year ($N = 366$) is:
$$N_{\text{eff}} \approx \frac{366}{3.0} \approx 122 \text{ independent samples}$$

- In **Approach A**: Eigenvalue separation between EOF1 ($56.17\%$) and EOF2 ($9.61\%$) satisfies $\lambda_1 - \lambda_2 \gg \Delta \lambda_1$, confirming that the monsoonal seasonal dipole is statistically degenerate-free.
- Beyond EOF4 ($2.37\%$), modes become closely spaced ($\Delta \lambda_k \sim \lambda_k - \lambda_{k+1}$), indicating that higher modes mix and represent synoptic noise.

### 4.3 Truncation Cutoffs & Variance Retention
Based on the scree spectrum:
- **Approach A (Annual Anomaly)**:
  - $\sim 75\%$ Variance: **5 PCs** ($75.08\%$ cumulative variance)
  - $\sim 80\%$ Variance: **9 PCs** ($80.50\%$ cumulative variance)
  - $\sim 85\%$ Variance: **15 PCs** ($85.46\%$ cumulative variance)
- **Approach B (Monthly Anomaly)**:
  - $\sim 75\%$ Variance: **28 PCs** ($75.06\%$ cumulative variance)
  - $\sim 80\%$ Variance: **39 PCs** ($80.23\%$ cumulative variance)

---

## 5. Unsupervised Regime Discovery & Evaluation

### 5.1 Clustering Algorithms Evaluated
1. **$K$-Means Clustering**: Minimizes within-cluster sum of squares using $k\text{-means}++$ centroid seeding (`random_state=42`).
2. **Gaussian Mixture Models (GMM)**: Soft probabilistic clustering fitting full covariance matrices across leading PCs.
3. **Agglomerative Hierarchical Clustering**: Deterministic agglomeration using Ward's minimum variance criterion.

### 5.2 Mathematical Evaluation Metrics
- **Silhouette Score**:
  $$s(i) = \frac{b(i) - a(i)}{\max(a(i), b(i))}, \quad S = \frac{1}{N} \sum_{i=1}^N s(i)$$
  Where $a(i)$ is mean intra-cluster distance, and $b(i)$ is mean nearest-cluster distance.
- **Davies–Bouldin Index (DBI)**: Ratio of within-cluster scatter to between-cluster separation (lower is superior).
- **Calinski–Harabasz Index (CHI)**: Ratio of between-cluster dispersion to within-cluster dispersion (higher is superior).

### 5.3 Calendar-Season Baseline Comparison
Discovered regimes are evaluated against the India Meteorological Department (IMD) standard 4-season calendar schedule:
- **Winter (JF)**: January–February
- **Pre-Monsoon / Summer (MAM)**: March–May
- **Southwest Summer Monsoon (JJAS)**: June–September
- **Post-Monsoon (OND)**: October–December

#### Comparison Metrics
- **Adjusted Rand Index (ARI)**: Corrected-for-chance measure of agreement between discovered regime labels and calendar seasons ($ARI \in [-1, 1]$, where $1$ indicates perfect agreement).
- **Normalized Mutual Information (NMI)**: Information-theoretic overlap metric ($NMI \in [0, 1]$).

---

## 6. Scientific Discussion: $K=4$ as an Operational Pilot Compromise

In the 2024 single-year pilot, $K$-Means clustering with **$K=4$** on the leading 5 PCs ($75.08\%$ variance) of Annual Anomaly was selected as the **primary pilot operational compromise**:
- **Objective Metric Superiority**: Silhouette Score = **0.4137** (higher than $K=5$: $0.4046$, and $K=3$: $0.3921$).
- **Cluster Population Health**: Minimum cluster size = **54 days** ($14.75\%$ of the year), preventing degenerate singleton clusters.
- **Meteorological Coherence**: Strong structural alignment with IMD seasons ($ARI = 0.5878, NMI = 0.5963$), while capturing data-driven physical transitions (e.g., pre-monsoon heat onset starting in mid-March rather than an arbitrary calendar boundary).

### The Multi-Year Reassessment Requirement
$K=4$ is strictly an **operational compromise for the 2024 pilot**, not a universally proven physical truth:
1. In a single annual cycle (2024), broad seasonal transitions naturally dominate atmospheric variance ($56.17\%$ in EOF1).
2. When expanding to the 10-year dataset (2015–2024), interannual variability (El Niño / La Niña events, Indian Ocean Dipole phases, active/break monsoon spells, drought vs. flood years) will introduce persistent synoptic states that cannot be captured by 4 broad regimes.
3. Multi-year regime stability analysis across 2015–2024 will objectively determine whether $K=4, 5, 6,$ or another cluster count is optimal, subject to scientific review and explicit approval.

---

## 7. Reanalysis Data vs. Direct Observations

It is essential to distinguish ECMWF ERA5 atmospheric reanalysis from direct meteorological station observations:

1. **Model–Data Synthesis**: ERA5 is not a direct station measurement; it is the output of a 4D-Var data assimilation system combining millions of global observations (radiosondes, satellites, aircraft, surface buoys) with the ECMWF Integrated Forecasting System (IFS Cy41r2).
2. **Spatial Representativeness**: An ERA5 grid cell ($0.25^\circ \times 0.25^\circ \approx 28\text{ km} \times 28\text{ km}$) represents an area-averaged atmospheric state. It smooths out localized convective thunderstorms and microclimates.
3. **Topographic Smoothing**: Over complex terrain (Himalayan ridges, Western Ghats escarpments), reanalysis surface elevation is smoothed, introducing local temperature and precipitation biases relative to valley floor stations.
4. **Physical Consistency Advantage**: Reanalysis provides physically consistent, mass-conserving, continuous spatial fields with zero missing coordinates, which is essential for mathematical EOF/PCA and spatial regime discovery.
