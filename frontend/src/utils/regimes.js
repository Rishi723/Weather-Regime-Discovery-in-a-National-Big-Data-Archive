// src/utils/regimes.js
// Regime color mapping and metadata — single source of truth.
// Verified against Phase 9B audit: cluster_index -> (name, dominant_season)

export const REGIME_META = {
  0: {
    id: 0,
    name: 'Post-Monsoon',
    shortName: 'Post-Monsoon',
    season: 'Post-Monsoon (OND)',
    color: '#0d9488',    // teal-600
    bgColor: '#ccfbf1',
    description:
      'Retreating southwest monsoon and onset of northeast monsoon. Dominant over peninsular India during October–December. Associated with low thermal gradient and declining moisture.',
    months: 'Oct – Dec',
  },
  1: {
    id: 1,
    name: 'Southwest Monsoon',
    shortName: 'SW Monsoon',
    season: 'Southwest Monsoon (JJAS)',
    color: '#0891b2',    // cyan-600
    bgColor: '#cffafe',
    description:
      'Active phase of the Indian summer monsoon. Characterised by high relative humidity, low mean sea-level pressure, and strong south-westerly low-level wind jets. Dominant June–September.',
    months: 'Jun – Sep',
  },
  2: {
    id: 2,
    name: 'Winter',
    shortName: 'Winter',
    season: 'Winter (JF)',
    color: '#6366f1',    // indigo-500
    bgColor: '#e0e7ff',
    description:
      'Continental anticyclonic regime driven by radiative cooling over the Indo-Gangetic Plain. Clear skies, strong surface temperature inversions, and low surface moisture characterise January–February.',
    months: 'Jan – Feb',
  },
  3: {
    id: 3,
    name: 'Pre-Monsoon',
    shortName: 'Pre-Monsoon',
    season: 'Pre-Monsoon (MAM)',
    color: '#d97706',    // amber-600
    bgColor: '#fef3c7',
    description:
      'Thermal low development over the northwest subcontinent. Intense surface heating, low pressure, strong dust convection, and pre-monsoon thunderstorm activity. Dominant March–May.',
    months: 'Mar – May',
  },
}

export const REGIME_COLORS = Object.fromEntries(
  Object.values(REGIME_META).map(r => [r.id, r.color])
)

export const RECHARTS_REGIME_COLORS = Object.values(REGIME_META).map(r => r.color)

// Variable display metadata
export const VARIABLE_META = {
  temperature_mean: { label: 'Temperature (Mean)', unit: 'K', shortLabel: 'Temp Mean' },
  temperature_min:  { label: 'Temperature (Min)', unit: 'K', shortLabel: 'Temp Min' },
  temperature_max:  { label: 'Temperature (Max)', unit: 'K', shortLabel: 'Temp Max' },
  relative_humidity_mean: { label: 'Relative Humidity', unit: '%', shortLabel: 'Rel. Humidity' },
  precipitation_total_mm: { label: 'Precipitation', unit: 'mm/day', shortLabel: 'Precip.' },
  wind_u_mean:  { label: 'Zonal Wind (U)', unit: 'm/s', shortLabel: 'Wind U' },
  wind_v_mean:  { label: 'Meridional Wind (V)', unit: 'm/s', shortLabel: 'Wind V' },
  wind_speed_mean: { label: 'Wind Speed', unit: 'm/s', shortLabel: 'Wind Speed' },
  mean_sea_level_pressure_hpa: { label: 'MSLP', unit: 'hPa', shortLabel: 'MSLP' },
  cloud_cover_mean: { label: 'Cloud Cover', unit: 'fraction', shortLabel: 'Cloud Cover' },
}

export const IMD_SEASONS = [
  'Winter (JF)',
  'Pre-Monsoon (MAM)',
  'Southwest Monsoon (JJAS)',
  'Post-Monsoon (OND)',
]

// Format date string -> regime name
export function getRegimeName(id) {
  return REGIME_META[id]?.name ?? `Regime ${id}`
}

export function getRegimeColor(id) {
  return REGIME_META[id]?.color ?? '#94a3b8'
}

// Format numeric metric with significant figures
export function fmtMetric(val, decimals = 4) {
  if (val == null) return '—'
  return Number(val).toFixed(decimals)
}

export function fmtPct(val) {
  if (val == null) return '—'
  return `${Number(val).toFixed(1)}%`
}
