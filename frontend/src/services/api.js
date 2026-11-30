// src/services/api.js
// Centralized API client — all calls go through here.
// No endpoint strings should appear anywhere else in the app.

const ENV_BASE = import.meta.env.VITE_API_BASE_URL?.trim().replace(/\/$/, '')
const BASE_URL = ENV_BASE ? `${ENV_BASE}/api` : '/api'

async function request(path, options = {}) {
  const url = `${BASE_URL}${path}`
  const res = await fetch(url, {
    headers: { 'Accept': 'application/json', ...options.headers },
    ...options,
  })
  if (!res.ok) {
    let detail = `HTTP ${res.status}`
    try { detail = (await res.json()).detail || detail } catch {}
    throw new Error(detail)
  }
  return res.json()
}

// --- Health ---
export const getHealth = () => request('/health')

// --- Dataset ---
export const getDataset = () => request('/dataset')

// --- Regimes ---
export const getRegimes = () => request('/regimes')
export const getDistribution = () => request('/regimes/distribution')
export const getTransitions = () => request('/regimes/transitions')
export const getCompositeList = () => request('/regimes/composites')
export const getComposite = (regimeId, model = 'Approach_A_KMeans_K4') =>
  request(`/regimes/${regimeId}/composites?model=${model}`)

// --- Daily ---
export const getDaily = (date) => request(`/daily/${date}`)
export const getDailyWeather = (date) => request(`/daily/${date}/weather`)

// --- Models ---
export const getPCA = () => request('/models/pca')
export const getMetrics = (includeAll = false) =>
  request(`/models/metrics${includeAll ? '?include_all=true' : ''}`)

// --- Figures ---
export const figureUrl = (category, filename) =>
  `${BASE_URL}/figures/${category}/${filename}`

// Clustering figure names
export const CLUSTERING_FIGURES = [
  '01_clustering_metrics_comparison_2021_2025.png',
  '02_season_baseline_alignment_2021_2025.png',
  '03_population_and_yearly_robustness_2021_2025.png',
  '04_regime_transition_matrices_2021_2025.png',
  '05_composites_Approach_A_KMeans_K4.png',
]

export const PCA_FIGURES = [
  '01_pca_scree_and_cumulative_variance_2021_2025.png',
  '02_eof_spatial_patterns_annual_2021_2025.png',
  '03_eof_spatial_patterns_monthly_2021_2025.png',
]
