// src/pages/Analytics.jsx
import { useQuery } from '@tanstack/react-query'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend,
} from 'recharts'
import { getDistribution, figureUrl } from '../services/api'
import { REGIME_META, fmtPct } from '../utils/regimes'
import { LoadingState, ErrorState } from '../components/LoadingState'
import RegimeBadge from '../components/RegimeBadge'

const IMD_SEASON_ORDER = [
  'Winter (JF)',
  'Pre-Monsoon (MAM)',
  'Southwest Monsoon (JJAS)',
  'Post-Monsoon (OND)',
]

const SEASON_SHORT = {
  'Winter (JF)': 'Winter (JF)',
  'Pre-Monsoon (MAM)': 'Pre-Monsoon',
  'Southwest Monsoon (JJAS)': 'SW Monsoon',
  'Post-Monsoon (OND)': 'Post-Monsoon',
}

export default function Analytics() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['distribution'],
    queryFn: getDistribution,
  })

  if (isLoading) return <LoadingState message="Loading regime analytics" />
  if (error) return <ErrorState message={error.message} />

  const regimes = data?.regimes ?? []
  const yearly = data?.yearly_distribution ?? {}
  const seasonal = data?.seasonal_distribution ?? {}
  const years = Object.keys(yearly).sort()

  const seasonalData = IMD_SEASON_ORDER.map(season => {
    const counts = seasonal[season] ?? [0, 0, 0, 0]
    const total = counts.reduce((a, b) => a + b, 0) || 1
    return {
      season: SEASON_SHORT[season] ?? season,
      ...Object.fromEntries(counts.map((c, i) => [`r${i}`, Math.round((c / total) * 100)])),
    }
  })

  const yearlyData = years.map(yr => {
    const obj = { year: yr }
    const counts = yearly[yr] ?? [0, 0, 0, 0]
    counts.forEach((c, i) => { obj[`r${i}`] = c })
    return obj
  })

  return (
    <div className="stack">
      <div className="grid-2-weighted">
        <div className="panel">
          <div className="panel-header">
            <div className="panel-header-main">
              <div className="panel-title">Regime Population Summary</div>
              <div className="panel-subtitle">Five-year totals across 1,826 days</div>
            </div>
          </div>
          <div className="panel-body--flush">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Regime</th>
                  <th>Days</th>
                  <th>Frequency</th>
                  <th>Dominant season</th>
                </tr>
              </thead>
              <tbody>
                {regimes.map(r => {
                  const meta = REGIME_META[r.regime_id]
                  return (
                    <tr key={r.regime_id}>
                      <td><RegimeBadge id={r.regime_id} size="sm" /></td>
                      <td className="mono" style={{ fontWeight: 500 }}>{r.days.toLocaleString()}</td>
                      <td>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                          <div style={{
                            width: 72,
                            height: 6,
                            borderRadius: 3,
                            background: 'var(--slate-100)',
                            overflow: 'hidden',
                            flexShrink: 0,
                          }}>
                            <div style={{
                              height: '100%',
                              borderRadius: 3,
                              width: `${Math.min(100, r.percentage * 2)}%`,
                              background: meta?.color,
                            }} />
                          </div>
                          <span className="mono">{fmtPct(r.percentage)}</span>
                        </div>
                      </td>
                      <td style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', whiteSpace: 'nowrap' }}>
                        {r.dominant_season}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">
            <div className="panel-header-main">
              <div className="panel-title">Seasonal Regime Composition</div>
              <div className="panel-subtitle">% of IMD season days assigned per regime</div>
            </div>
          </div>
          <div className="panel-body">
            <ResponsiveContainer width="100%" height={232}>
              <BarChart data={seasonalData} barSize={24} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                <CartesianGrid vertical={false} stroke="#e2e8f0" strokeDasharray="2 2" />
                <XAxis dataKey="season" interval={0} tick={{ fontSize: 11, fill: '#475569', fontFamily: 'Inter' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b', fontFamily: 'IBM Plex Mono' }} axisLine={false} tickLine={false} unit="%" domain={[0, 100]} />
                <Tooltip
                  contentStyle={{ fontFamily: 'Inter, sans-serif', fontSize: 12, border: '1px solid #cbd5e1', borderRadius: 8 }}
                  formatter={(v, name) => {
                    const idx = parseInt(name.replace('r', ''), 10)
                    return [`${v}%`, REGIME_META[idx]?.name ?? name]
                  }}
                />
                <Legend
                  iconType="circle"
                  iconSize={8}
                  formatter={(name) => {
                    const idx = parseInt(name.replace('r', ''), 10)
                    return <span style={{ fontSize: 12, color: '#334155' }}>{REGIME_META[idx]?.shortName ?? name}</span>
                  }}
                />
                {[0, 1, 2, 3].map(i => (
                  <Bar
                    key={i}
                    dataKey={`r${i}`}
                    stackId="a"
                    fill={REGIME_META[i]?.color}
                    name={`r${i}`}
                    isAnimationActive={false}
                  />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Year-by-year breakdown */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">Annual Regime Distribution</div>
          <div className="panel-subtitle">Days per regime · 2021–2025</div>
        </div>
        <div className="panel-body">
          <ResponsiveContainer width="100%" height={230}>
            <BarChart data={yearlyData} barSize={32} margin={{ top: 8, right: 12, left: 6, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="#e2e8f0" strokeDasharray="2 2" />
              <XAxis dataKey="year" tick={{ fontSize: 12, fill: '#475569', fontFamily: 'IBM Plex Mono' }} axisLine={false} tickLine={false} />
              <YAxis
                tick={{ fontSize: 11, fill: '#64748b', fontFamily: 'IBM Plex Mono' }}
                axisLine={false}
                tickLine={false}
                label={{ value: 'Days', angle: -90, position: 'insideLeft', fontSize: 11, fill: '#64748b', dy: 20 }}
              />
              <Tooltip
                contentStyle={{ fontFamily: 'Inter, sans-serif', fontSize: 12, border: '1px solid #cbd5e1', borderRadius: 8 }}
                formatter={(v, name) => {
                  const idx = parseInt(name.replace('r', ''), 10)
                  return [`${v} days`, REGIME_META[idx]?.name ?? name]
                }}
              />
              <Legend
                iconType="circle"
                iconSize={8}
                formatter={(name) => {
                  const idx = parseInt(name.replace('r', ''), 10)
                  return <span style={{ fontSize: 12, color: '#334155' }}>{REGIME_META[idx]?.name ?? name}</span>
                }}
              />
              {[0, 1, 2, 3].map(i => (
                <Bar
                  key={i}
                  dataKey={`r${i}`}
                  stackId="a"
                  fill={REGIME_META[i]?.color}
                  name={`r${i}`}
                  isAnimationActive={false}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>

          <div className="table-scroll" style={{ marginTop: 'var(--space-6)' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Year</th>
                  {regimes.map(r => <th key={r.regime_id}>{REGIME_META[r.regime_id]?.shortName}</th>)}
                  <th>Total</th>
                </tr>
              </thead>
              <tbody>
                {years.map(yr => {
                  const counts = yearly[yr] ?? [0, 0, 0, 0]
                  return (
                    <tr key={yr}>
                      <td className="mono" style={{ fontWeight: 500 }}>{yr}</td>
                      {counts.map((c, i) => <td key={i} className="mono">{c}</td>)}
                      <td className="mono" style={{ fontWeight: 500 }}>{counts.reduce((a, b) => a + b, 0)}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Regime physical interpretations */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">Regime Physical Interpretations</div>
          <div className="panel-subtitle">Verified against Phase 9B independent scientific audit</div>
        </div>
        <div className="panel-body">
          <div className="callout-grid">
            {Object.values(REGIME_META).map(meta => (
              <div
                key={meta.id}
                className="callout-card"
                style={{
                  borderLeftColor: meta.color,
                  background: 'var(--surface-raised)',
                }}
              >
                <RegimeBadge id={meta.id} size="sm" />
                <p style={{ marginTop: 'var(--space-3)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 'var(--leading-relaxed)' }}>
                  {meta.description}
                </p>
                <div className="mono" style={{ marginTop: 'var(--space-2)', fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                  Peak season: {meta.months}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Published robustness figure */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">Population and Inter-Annual Robustness</div>
        </div>
        <div className="panel-body" style={{ padding: 'var(--space-4)' }}>
          <img
            src={figureUrl('clustering', '03_population_and_yearly_robustness_2021_2025.png')}
            alt="Population and yearly robustness"
            style={{ width: '100%', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-hairline)' }}
            onError={(e) => { e.target.style.display = 'none' }}
          />
        </div>
      </div>
    </div>
  )
}
