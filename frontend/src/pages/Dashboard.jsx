// src/pages/Dashboard.jsx
import { useQuery } from '@tanstack/react-query'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  PieChart, Pie, Cell, ResponsiveContainer, Legend,
} from 'recharts'
import { Link } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import { getDataset, getDistribution, getMetrics } from '../services/api'
import { REGIME_META, fmtMetric, fmtPct } from '../utils/regimes'
import { LoadingState, ErrorState } from '../components/LoadingState'
import RegimeBadge from '../components/RegimeBadge'

function StatCell({ label, value, unit, note }) {
  return (
    <div className="stat-cell">
      <div className="stat-label">{label}</div>
      <div className="stat-value">
        {value}
        {unit && <span className="stat-unit">{unit}</span>}
      </div>
      {note && <div className="stat-note">{note}</div>}
    </div>
  )
}

const CUSTOM_PIE_LABEL = ({ cx, cy, midAngle, outerRadius, percent }) => {
  const r = outerRadius + 22
  const x = cx + r * Math.cos(-midAngle * Math.PI / 180)
  const y = cy + r * Math.sin(-midAngle * Math.PI / 180)
  return (
    <text
      x={x}
      y={y}
      fill="#334155"
      textAnchor="middle"
      dominantBaseline="central"
      fontSize={11}
      fontFamily="IBM Plex Mono, monospace"
    >
      {`${(percent * 100).toFixed(1)}%`}
    </text>
  )
}

export default function Dashboard() {
  const { data: dataset, isLoading: l1, error: e1 } = useQuery({ queryKey: ['dataset'], queryFn: getDataset })
  const { data: dist, isLoading: l2, error: e2 } = useQuery({ queryKey: ['distribution'], queryFn: getDistribution })
  const { data: metrics } = useQuery({ queryKey: ['metrics'], queryFn: getMetrics })

  if (l1 || l2) return <LoadingState message="Loading research overview" />
  if (e1 || e2) return <ErrorState message={e1?.message || e2?.message} />

  const pm = metrics?.primary_model
  const regimes = dist?.regimes ?? []
  const yearly = dist?.yearly_distribution ?? {}

  const pieData = regimes.map(r => ({
    name: REGIME_META[r.regime_id]?.name ?? r.regime_name,
    value: r.days,
    id: r.regime_id,
  }))

  const years = Object.keys(yearly).sort()
  const yearlyData = years.map(yr => {
    const counts = yearly[yr]
    const obj = { year: yr }
    counts.forEach((c, i) => { obj[`r${i}`] = c })
    return obj
  })

  return (
    <div className="stack">
      {/* Study metadata and headline score strip */}
      <div className="stat-row">
        <StatCell label="Study period" value="2021–2025" note="ERA5 reanalysis archive" />
        <StatCell label="Daily observations" value="1,826" unit="days" note="2021-01-01 to 2025-12-31" />
        <StatCell label="Grid resolution" value="0.25°" note="125 × 121 · 15,125 cells" />
        <StatCell label="Spatial domain" value="India" note="6°N–37°N · 68°E–98°E" />
        <StatCell
          label="PCA subspace"
          value={pm ? `${pm.n_components ?? 12}` : '12'}
          unit="PCs"
          note={`${dataset?.primary_model?.n_components ?? 12} PCs · 80.28% variance`}
        />
        <StatCell
          label="Silhouette score"
          value={pm ? fmtMetric(pm.silhouette_score, 4) : '—'}
          note="Approach A · K-Means K=4"
        />
      </div>

      {/* Regimes table + frequency donut */}
      <div className="grid-2-weighted">
        <div className="panel">
          <div className="panel-header">
            <div className="panel-header-main">
              <div className="panel-title">Four Identified Weather Regimes</div>
              <div className="panel-subtitle">
                Approach A · K-Means · K=4 · 12 PCs · 80.28% explained variance
              </div>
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
                {regimes.map(r => (
                  <tr key={r.regime_id}>
                    <td><RegimeBadge id={r.regime_id} size="sm" /></td>
                    <td className="mono">{r.days.toLocaleString()}</td>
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
                            width: `${Math.min(100, r.percentage * 2)}%`,
                            height: '100%',
                            borderRadius: 3,
                            background: REGIME_META[r.regime_id]?.color,
                          }} />
                        </div>
                        <span className="mono">{fmtPct(r.percentage)}</span>
                      </div>
                    </td>
                    <td style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-xs)', whiteSpace: 'nowrap' }}>
                      {r.dominant_season}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">
            <div className="panel-header-main">
              <div className="panel-title">Regime Frequency Distribution</div>
              <div className="panel-subtitle">Share of 1,826 classified days</div>
            </div>
          </div>
          <div className="panel-body" style={{ display: 'flex', justifyContent: 'center' }}>
            <ResponsiveContainer width="100%" height={248}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="48%"
                  innerRadius={56}
                  outerRadius={86}
                  paddingAngle={2}
                  dataKey="value"
                  labelLine={false}
                  label={CUSTOM_PIE_LABEL}
                  isAnimationActive={false}
                >
                  {pieData.map((entry) => (
                    <Cell key={entry.id} fill={REGIME_META[entry.id]?.color} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(v) => [`${Number(v).toLocaleString()} days`, 'Count']}
                  contentStyle={{
                    fontFamily: 'Inter, sans-serif',
                    fontSize: 12,
                    border: '1px solid #cbd5e1',
                    borderRadius: 8,
                  }}
                />
                <Legend
                  iconType="circle"
                  iconSize={8}
                  formatter={(val) => <span style={{ fontSize: 12, color: '#334155' }}>{val}</span>}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Yearly distribution */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">Year-by-Year Regime Composition</div>
          <div className="panel-subtitle">Days per regime · 2021–2025</div>
        </div>
        <div className="panel-body">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={yearlyData} barSize={32} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="#e2e8f0" strokeDasharray="2 2" />
              <XAxis dataKey="year" tick={{ fontSize: 12, fill: '#475569', fontFamily: 'IBM Plex Mono' }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11, fill: '#64748b', fontFamily: 'IBM Plex Mono' }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{
                  fontFamily: 'Inter, sans-serif',
                  fontSize: 12,
                  border: '1px solid #cbd5e1',
                  borderRadius: 8,
                }}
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
        </div>
      </div>

      {/* Primary model metrics strip */}
      {pm && (
        <div className="panel panel--keybar" style={{ borderLeftColor: 'var(--teal-600)' }}>
          <div className="panel-header">
            <div className="panel-header-main">
              <div className="panel-title">Primary Model Evaluation Metrics</div>
              <div className="panel-subtitle mono">{pm.experiment_id}</div>
            </div>
            <Link to="/performance" className="btn btn-secondary btn-sm">
              <span>Full diagnostics</span>
              <ArrowRight size={14} strokeWidth={1.5} aria-hidden="true" />
            </Link>
          </div>
          <div className="panel-body">
            <div className="stat-row" style={{ marginBottom: 0 }}>
              <StatCell label="Silhouette" value={fmtMetric(pm.silhouette_score, 4)} note="Geometric separation" />
              <StatCell label="Davies–Bouldin" value={fmtMetric(pm.davies_bouldin, 4)} note="Lower = tighter compactness" />
              <StatCell label="Calinski–Harabasz" value={fmtMetric(pm.calinski_harabasz, 1)} note="Between vs within variance" />
              <StatCell label="Seasonal ARI" value={fmtMetric(pm.ari_season, 4)} note="Alignment vs IMD seasons" />
              <StatCell label="Mean duration" value={fmtMetric(pm.mean_duration_days, 1)} unit="days" note="Mean contiguous spell" />
              <StatCell label="Mean persistence" value={fmtPct(pm.mean_persistence ? pm.mean_persistence * 100 : null)} note="Mean diagonal transition" />
            </div>
          </div>
        </div>
      )}

      {/* Scientific workflow summary */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">Scientific Methodology</div>
          <div className="panel-subtitle">Six-stage ERA5 analysis workflow</div>
        </div>
        <div className="panel-body">
          <div className="grid-3" style={{ gap: 'var(--space-5)' }}>
            {[
              { step: '01', title: 'Data Acquisition', body: 'ERA5 hourly reanalysis (ECMWF). Seven surface variables at 0.25° resolution across 2021–2025.' },
              { step: '02', title: 'Preprocessing', body: 'Daily aggregation into 11 meteorological features with quality bounds over 6°N–37°N, 68°E–98°E.' },
              { step: '03', title: 'Feature Engineering', body: 'Grid-cell temporal-mean anomaly (Approach A), domain standardization, and area-weighted 90,750-dim vectors.' },
              { step: '04', title: 'PCA Decomposition', body: 'Randomized SVD extracting 75 components. The leading 12 PCs retain 80.28% variance under Approach A.' },
              { step: '05', title: 'Clustering', body: '192 configurations evaluated across 2 anomaly approaches, 4 algorithms, 4 PCA truncations, and K=3 to 8.' },
              { step: '06', title: 'Model Selection', body: 'Approach A K-Means (K=4, 12 PCs) selected with seasonal ARI 0.5937 and validated physical coherence.' },
            ].map(({ step, title, body }) => (
              <div key={step} style={{ display: 'flex', gap: 'var(--space-3)' }}>
                <div style={{
                  width: 28,
                  height: 28,
                  borderRadius: 'var(--radius-sm)',
                  background: 'var(--navy-800)',
                  color: 'var(--cyan-400)',
                  fontSize: 11,
                  fontWeight: 500,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                  fontFamily: 'var(--font-mono)',
                  marginTop: 2,
                }}>
                  {step}
                </div>
                <div>
                  <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 4 }}>
                    {title}
                  </div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 'var(--leading-relaxed)' }}>
                    {body}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
