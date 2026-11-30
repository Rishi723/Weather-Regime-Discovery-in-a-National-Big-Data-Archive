// src/pages/Explorer.jsx
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ChevronLeft, ChevronRight, CalendarDays } from 'lucide-react'
import { getDaily, getDailyWeather } from '../services/api'
import { REGIME_META } from '../utils/regimes'
import { LoadingState, ErrorState } from '../components/LoadingState'
import RegimeBadge from '../components/RegimeBadge'

const DEFAULT_WEATHER_ROWS = [
  { key: 'temperature', label: 'Temperature', unit: '°C' },
  { key: 'humidity', label: 'Humidity', unit: '%' },
  { key: 'rainfall', label: 'Rainfall', unit: 'mm/day' },
  { key: 'wind_speed', label: 'Wind Speed', unit: 'm/s' },
  { key: 'pressure', label: 'Pressure', unit: 'hPa' },
]

const LEVEL_TAG_CLASS = {
  Low: 'tag',
  Moderate: 'tag tag-cyan',
  High: 'tag tag-amber',
}

function formatIndicatorValue(value, unit) {
  if (value == null || Number.isNaN(Number(value))) return 'Not available'
  const num = Number(value).toFixed(1)
  return unit === '%' ? `${num}%` : `${num} ${unit}`
}

function formatAnomaly(anomaly, unit) {
  if (anomaly == null || Number.isNaN(Number(anomaly))) return null
  const raw = Number(anomaly)
  const num = Math.abs(raw) < 0.05 ? 0 : raw
  const sign = num >= 0 ? '+' : ''
  return unit === '%' ? `${sign}${num.toFixed(1)}%` : `${sign}${num.toFixed(1)} ${unit}`
}

function formatNum(value) {
  if (value == null || Number.isNaN(Number(value))) return '—'
  return Number(value).toFixed(1)
}

function addDays(dateStr, n) {
  const d = new Date(`${dateStr}T00:00:00Z`)
  d.setUTCDate(d.getUTCDate() + n)
  return d.toISOString().slice(0, 10)
}

function isInRange(dateStr) {
  return dateStr >= '2021-01-01' && dateStr <= '2025-12-31'
}

const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

export default function Explorer() {
  const [selectedDate, setSelectedDate] = useState('2024-06-15')
  const [inputDate, setInputDate] = useState('2024-06-15')

  const inRange = isInRange(selectedDate)

  const { data, isLoading, error } = useQuery({
    queryKey: ['daily', selectedDate],
    queryFn: () => getDaily(selectedDate),
    enabled: inRange,
    staleTime: 60 * 60 * 1000,
  })

  const {
    data: weatherData,
    isLoading: weatherLoading,
    isError: weatherError,
  } = useQuery({
    queryKey: ['daily-weather', selectedDate],
    queryFn: () => getDailyWeather(selectedDate),
    enabled: inRange && Boolean(data),
    staleTime: 60 * 60 * 1000,
    retry: 1,
  })

  function navigate(n) {
    const next = addDays(selectedDate, n)
    if (isInRange(next)) {
      setSelectedDate(next)
      setInputDate(next)
    }
  }

  function handleApply() {
    if (isInRange(inputDate)) setSelectedDate(inputDate)
  }

  const regime = data?.primary_regime
  const meta = regime ? REGIME_META[regime.regime_id] : null

  const experiments = data?.all_experiments ?? {}
  const expKeys = Object.keys(experiments)

  return (
    <div className="stack">
      {/* Date controls */}
      <div className="panel">
        <div className="panel-body" style={{ padding: 'var(--space-4) var(--space-5)' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-3)', alignItems: 'center' }}>
            <CalendarDays size={16} strokeWidth={1.5} color="var(--text-muted)" aria-hidden="true" />
            <label htmlFor="explorer-date-input" style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', fontWeight: 500 }}>
              Observation date
            </label>
            <input
              id="explorer-date-input"
              type="date"
              className="field-input"
              value={inputDate}
              min="2021-01-01"
              max="2025-12-31"
              onChange={e => setInputDate(e.target.value)}
            />
            <button type="button" className="btn btn-primary btn-sm" onClick={handleApply}>
              Apply date
            </button>
            <div style={{ height: 24, width: 1, background: 'var(--border-hairline)', margin: '0 var(--space-1)' }} />
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => navigate(-1)}
              disabled={!isInRange(addDays(selectedDate, -1))}
            >
              <ChevronLeft size={14} strokeWidth={1.5} aria-hidden="true" />
              <span>Previous</span>
            </button>
            <span className="mono" style={{ color: 'var(--text-primary)', fontWeight: 500, padding: '0 var(--space-1)' }}>
              {selectedDate}
            </span>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => navigate(1)}
              disabled={!isInRange(addDays(selectedDate, 1))}
            >
              <span>Next</span>
              <ChevronRight size={14} strokeWidth={1.5} aria-hidden="true" />
            </button>
          </div>
        </div>
      </div>

      {!inRange && (
        <div className="panel">
          <div className="panel-body" style={{ color: 'var(--red-700)', fontSize: 'var(--text-sm)' }}>
            Date {selectedDate} is outside the analysis period (2021-01-01 to 2025-12-31).
          </div>
        </div>
      )}

      {inRange && isLoading && <LoadingState message="Loading daily assignment" />}
      {inRange && error && <ErrorState message={error.message} />}

      {data && meta && (
        <>
          <div className="grid-2">
            <div className="panel panel--keybar" style={{ borderLeftColor: meta.color }}>
              <div className="panel-header">
                <div className="panel-header-main">
                  <div className="panel-title">Primary Regime Assignment</div>
                  <div className="panel-subtitle">Approach A · K-Means · K=4 · 12 PCs</div>
                </div>
                <RegimeBadge id={regime.regime_id} />
              </div>
              <div className="panel-body">
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 'var(--space-4)' }}>
                  {[
                    ['Date (ISO)', data.date, true],
                    ['IMD season', data.season, false],
                    ['Year', data.year, true],
                    ['Month', MONTH_NAMES[data.month - 1], false],
                    ['Cluster index', regime.regime_id, true],
                    ['Dominant season', regime.dominant_season, false],
                  ].map(([label, val, isMono]) => (
                    <div key={label}>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', fontWeight: 500, marginBottom: 4 }}>
                        {label}
                      </div>
                      <div className={isMono ? 'mono' : ''} style={{ fontSize: 'var(--text-sm)', color: 'var(--text-primary)', fontWeight: 500 }}>
                        {val}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">
                <div className="panel-title">Regime Physical Context</div>
              </div>
              <div className="panel-body">
                <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', lineHeight: 'var(--leading-relaxed)', marginBottom: 'var(--space-4)' }}>
                  {meta.description}
                </p>

                <div
                  style={{
                    borderTop: '1px solid var(--border-hairline)',
                    paddingTop: 'var(--space-4)',
                    marginBottom: 'var(--space-4)',
                  }}
                >
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'baseline',
                      flexWrap: 'wrap',
                      gap: 'var(--space-1) var(--space-3)',
                      marginBottom: 'var(--space-2)',
                    }}
                  >
                    <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--text-primary)' }}>
                      Weather Characteristics
                    </div>
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                      Selected day ({data.date}) &amp; {weatherData?.month_label ?? 'monthly'} variation
                    </div>
                  </div>

                  {weatherLoading ? (
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', padding: 'var(--space-2) 0' }}>
                      Loading daily weather indicators…
                    </div>
                  ) : (
                    <div>
                      {(weatherData?.indicators?.length ? weatherData.indicators : DEFAULT_WEATHER_ROWS).map((ind, idx, arr) => {
                        const isAvailable = !weatherError && ind.available && ind.value != null
                        const anomalyStr = isAvailable ? formatAnomaly(ind.anomaly, ind.unit) : null
                        const unitSuffix = ind.unit === '%' ? '%' : ` ${ind.unit}`
                        const hasMonthly = isAvailable && ind.monthly_min != null && ind.monthly_max != null
                        const hasGridExtremes = isAvailable && ind.monthly_grid_min != null && ind.monthly_grid_max != null
                        return (
                          <div
                            key={ind.key}
                            style={{
                              padding: 'var(--space-2) 0',
                              borderBottom: idx < arr.length - 1 ? '1px solid var(--slate-100)' : 'none',
                            }}
                          >
                            <div
                              style={{
                                display: 'flex',
                                justifyContent: 'space-between',
                                alignItems: 'center',
                                flexWrap: 'wrap',
                                gap: 'var(--space-1) var(--space-3)',
                              }}
                            >
                              <span style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', fontWeight: 500 }}>
                                {ind.label}
                              </span>

                              {isAvailable ? (
                                <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
                                  <span className="mono" style={{ fontSize: 'var(--text-sm)', color: 'var(--text-primary)', fontWeight: 500 }}>
                                    {formatIndicatorValue(ind.value, ind.unit)}
                                  </span>
                                  {anomalyStr && (
                                    <span
                                      className="mono"
                                      style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}
                                      title="Daily anomaly relative to 2021–2025 climatological mean"
                                    >
                                      ({anomalyStr} vs. 5-yr mean)
                                    </span>
                                  )}
                                  <span style={{ color: 'var(--text-muted)', fontSize: 'var(--text-xs)' }} aria-hidden="true">—</span>
                                  <span className={LEVEL_TAG_CLASS[ind.level] || 'tag'}>
                                    {ind.level ?? 'Not available'}
                                  </span>
                                </div>
                              ) : (
                                <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                                  Not available
                                </span>
                              )}
                            </div>

                            {hasMonthly && (
                              <div
                                className="mono"
                                style={{
                                  fontSize: 11,
                                  color: 'var(--text-muted)',
                                  marginTop: 3,
                                  lineHeight: 1.45,
                                }}
                              >
                                {weatherData.month_label} ({weatherData.month_days} d) · Daily domain min/med/mean/max:{' '}
                                {formatNum(ind.monthly_min)} / {formatNum(ind.monthly_median)} / {formatNum(ind.monthly_mean)} / {formatNum(ind.monthly_max)}{unitSuffix}
                                {hasGridExtremes && (
                                  <> · Observed grid extremes: {formatNum(ind.monthly_grid_min)} to {formatNum(ind.monthly_grid_max)}{unitSuffix}</>
                                )}
                              </div>
                            )}
                          </div>
                        )
                      })}
                    </div>
                  )}

                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 'var(--space-2)', lineHeight: 1.4 }}>
                    Levels (Low / Moderate / High) reflect 2021–2025 daily terciles across India (6°N–37°N, 68°E–98°E); monthly statistics capture all daily domain values and full grid-cell extremes without clipping.
                  </div>
                </div>

                <div style={{ display: 'flex', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
                  <span className="tag tag-cyan">Approach A</span>
                  <span className="tag">K-Means K=4</span>
                  <span className="tag">12 PCs</span>
                  <span className="tag">{meta.months}</span>
                </div>
              </div>
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <div className="panel-header-main">
                <div className="panel-title">All {expKeys.length} Experiment Assignments</div>
                <div className="panel-subtitle mono">{data.date} · 2 approaches × 3 algorithms × 6 K values</div>
              </div>
            </div>
            <div className="panel-body--flush">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Experiment identifier</th>
                    <th>Cluster label</th>
                  </tr>
                </thead>
                <tbody>
                  {expKeys.map(k => {
                    const isPrimary = k === 'appA_K-Means_k4'
                    return (
                      <tr key={k} style={isPrimary ? { background: 'var(--teal-100)' } : undefined}>
                        <td>
                          <span className="mono">{k}</span>
                          {isPrimary && (
                            <span className="tag tag-teal" style={{ marginLeft: 'var(--space-2)' }}>Primary</span>
                          )}
                        </td>
                        <td><span className="mono">{experiments[k]}</span></td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
