// src/pages/Performance.jsx
import { useQuery } from '@tanstack/react-query'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine,
} from 'recharts'
import { getPCA, getMetrics, figureUrl } from '../services/api'
import { LoadingState, ErrorState } from '../components/LoadingState'
import { fmtMetric, fmtPct } from '../utils/regimes'

export default function Performance() {
  const { data: pca, isLoading: l1, error: e1 } = useQuery({ queryKey: ['pca'], queryFn: getPCA })
  const { data: metrics, isLoading: l2, error: e2 } = useQuery({
    queryKey: ['metrics-all'],
    queryFn: () => getMetrics(true),
  })

  if (l1 || l2) return <LoadingState message="Loading model performance data" />
  if (e1 || e2) return <ErrorState message={e1?.message || e2?.message} />

  const approachA = pca?.approach_a
  const approachB = pca?.approach_b
  const pm = metrics?.primary_model
  const all = metrics?.all_experiments ?? []
  const k3Model = all.find(
    e => e.anomaly_approach === 'Approach_A' && e.algorithm === 'K-Means' && e.n_components === 12 && e.k_clusters === 3
  )

  const screeDataA = approachA?.explained_variance_ratio?.map((v, i) => ({
    pc: i + 1,
    variance: parseFloat((v * 100).toFixed(2)),
    cumulative: parseFloat((approachA.cumulative_variance[i] * 100).toFixed(2)),
  })) ?? []

  const screeDataB = (approachB?.cumulative_variance ?? []).slice(0, 75).map((v, i) => ({
    pc: i + 1,
    cumulative: parseFloat((v * 100).toFixed(2)),
    variance: parseFloat(((approachB.explained_variance_ratio[i] ?? 0) * 100).toFixed(2)),
  }))

  return (
    <div className="stack">
      {/* Primary model metrics */}
      {pm && (
        <div className="panel panel--keybar" style={{ borderLeftColor: 'var(--teal-600)' }}>
          <div className="panel-header">
            <div className="panel-header-main">
              <div className="panel-title">Primary Model: Approach A · K-Means · K=4 · 12 PCs</div>
              <div className="panel-subtitle mono">{pm.experiment_id}</div>
            </div>
            <span className="tag tag-teal">Selected Model</span>
          </div>
          <div className="panel-body">
            <div className="stat-row" style={{ marginBottom: 0 }}>
              {[
                ['Silhouette', fmtMetric(pm.silhouette_score, 4), 'Internal cluster separation'],
                ['Davies–Bouldin', fmtMetric(pm.davies_bouldin, 4), 'Lower = compact clusters'],
                ['Calinski–Harabasz', fmtMetric(pm.calinski_harabasz, 1), 'Between vs within variance'],
                ['Seasonal ARI', fmtMetric(pm.ari_season, 4), 'Agreement vs IMD calendar seasons'],
                ['Mean persistence', fmtPct(pm.mean_persistence ? pm.mean_persistence * 100 : null), 'Mean diagonal transition'],
                ['Mean duration', `${fmtMetric(pm.mean_duration_days, 1)} d`, 'Mean contiguous spell length'],
              ].map(([label, val, note]) => (
                <div key={label} className="stat-cell">
                  <div className="stat-label">{label}</div>
                  <div className="stat-value">{val}</div>
                  <div className="stat-note">{note}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* PCA scree plots */}
      <div className="grid-2">
        <div className="panel">
          <div className="panel-header">
            <div className="panel-header-main">
              <div className="panel-title">Approach A — PCA Scree Plot</div>
              <div className="panel-subtitle">Grand-mean anomaly · 75 components computed</div>
            </div>
          </div>
          <div className="panel-body">
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={screeDataA.slice(0, 30)} margin={{ top: 24, right: 16, left: -8, bottom: 8 }}>
                <CartesianGrid stroke="#e2e8f0" strokeDasharray="2 2" />
                <XAxis
                  dataKey="pc"
                  ticks={[1, 5, 10, 12, 15, 20, 25, 30]}
                  label={{ value: 'PC', position: 'insideBottomRight', fontSize: 11, fill: '#64748b', offset: -2 }}
                  tick={{ fontSize: 11, fill: '#475569', fontFamily: 'IBM Plex Mono' }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis tick={{ fontSize: 11, fill: '#64748b', fontFamily: 'IBM Plex Mono' }} axisLine={false} tickLine={false} unit="%" />
                <Tooltip
                  contentStyle={{ fontFamily: 'Inter, sans-serif', fontSize: 12, border: '1px solid #cbd5e1', borderRadius: 8 }}
                  formatter={(v, name) => [`${v}%`, name === 'variance' ? 'Explained' : 'Cumulative']}
                />
                <ReferenceLine
                  x={12}
                  stroke="#0891b2"
                  strokeDasharray="4 2"
                  label={{ value: '12 PCs', position: 'top', fontSize: 11, fill: '#0e7490', dy: -4 }}
                />
                <ReferenceLine
                  y={80.28}
                  stroke="#0d9488"
                  strokeDasharray="4 2"
                  label={{ value: '80.28%', position: 'insideBottomRight', fontSize: 10, fill: '#0f766e', dy: 14 }}
                />
                <Line type="monotone" dataKey="cumulative" stroke="#0891b2" strokeWidth={2} dot={false} name="cumulative" isAnimationActive={false} />
                <Line type="monotone" dataKey="variance" stroke="#64748b" strokeWidth={1.5} dot={false} name="variance" isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-4)', marginTop: 'var(--space-4)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
              <div><strong style={{ color: 'var(--text-primary)', fontWeight: 600 }}>75% var.:</strong> 8 PCs</div>
              <div><strong style={{ color: 'var(--teal-700)', fontWeight: 600 }}>80.28% var.:</strong> 12 PCs (selected)</div>
              <div><strong style={{ color: 'var(--text-primary)', fontWeight: 600 }}>85% var.:</strong> 21 PCs</div>
              <div className="mono">EOF1 = {fmtPct(approachA?.eof1_variance)}</div>
            </div>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">
            <div className="panel-header-main">
              <div className="panel-title">Approach B — PCA Scree Plot</div>
              <div className="panel-subtitle">Monthly climatological anomaly · 75 components</div>
            </div>
          </div>
          <div className="panel-body">
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={screeDataB} margin={{ top: 24, right: 16, left: -8, bottom: 8 }}>
                <CartesianGrid stroke="#e2e8f0" strokeDasharray="2 2" />
                <XAxis
                  dataKey="pc"
                  ticks={[1, 15, 30, 45, 53, 60, 75]}
                  label={{ value: 'PC', position: 'insideBottomRight', fontSize: 11, fill: '#64748b', offset: -2 }}
                  tick={{ fontSize: 11, fill: '#475569', fontFamily: 'IBM Plex Mono' }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis tick={{ fontSize: 11, fill: '#64748b', fontFamily: 'IBM Plex Mono' }} axisLine={false} tickLine={false} unit="%" />
                <Tooltip
                  contentStyle={{ fontFamily: 'Inter, sans-serif', fontSize: 12, border: '1px solid #cbd5e1', borderRadius: 8 }}
                  formatter={(v, name) => [`${v}%`, name === 'variance' ? 'Explained' : 'Cumulative']}
                />
                <ReferenceLine
                  x={53}
                  stroke="#64748b"
                  strokeDasharray="4 2"
                  label={{ value: '53 PCs', position: 'top', fontSize: 11, fill: '#475569', dy: -4 }}
                />
                <ReferenceLine
                  y={80.14}
                  stroke="#64748b"
                  strokeDasharray="4 2"
                  label={{ value: '80.14%', position: 'insideTopLeft', fontSize: 10, fill: '#475569', dy: -4 }}
                />
                <Line type="monotone" dataKey="cumulative" stroke="#475569" strokeWidth={2} dot={false} name="cumulative" isAnimationActive={false} />
                <Line type="monotone" dataKey="variance" stroke="#94a3b8" strokeWidth={1.5} dot={false} name="variance" isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
            <div style={{ marginTop: 'var(--space-4)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 1.65 }}>
              <span className="mono">EOF1 = {fmtPct(approachB?.eof1_variance)}</span> (vs <span className="mono">{fmtPct(approachA?.eof1_variance)}</span> in Approach A). Approach B requires <span className="mono">{approachB?.k_targets?.['80%']} PCs</span> to reach 80% cumulative variance, reflecting dispersed intra-seasonal synoptic variability.
            </div>
          </div>
        </div>
      </div>

      {/* K=4 rationale */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">Model Selection Rationale — K=3 vs K=4</div>
          <div className="panel-subtitle">Distinguishing geometric compactness from seasonal benchmark agreement</div>
        </div>
        <div className="panel-body">
          <div className="grid-2" style={{ gap: 'var(--space-6)' }}>
            <div className="table-scroll">
              <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 'var(--space-3)' }}>
                Geometric vs seasonal alignment comparison (12 PCs)
              </div>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Metric</th>
                    <th>K=3</th>
                    <th>K=4 (Selected)</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>Silhouette (geometric)</td>
                    <td className="mono">{fmtMetric(k3Model?.silhouette_score ?? 0.3485, 4)}</td>
                    <td className="mono" style={{ fontWeight: 600 }}>{fmtMetric(pm?.silhouette_score ?? 0.3310, 4)}</td>
                  </tr>
                  <tr>
                    <td>Seasonal ARI (alignment)</td>
                    <td className="mono">{fmtMetric(k3Model?.ari_season ?? 0.5213, 4)}</td>
                    <td className="mono" style={{ fontWeight: 600, color: 'var(--teal-700)' }}>{fmtMetric(pm?.ari_season ?? 0.5937, 4)}</td>
                  </tr>
                  <tr>
                    <td>Discovered regimes</td>
                    <td className="mono">3</td>
                    <td className="mono" style={{ fontWeight: 600, color: 'var(--teal-700)' }}>4 (distinct IMD seasons)</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div>
              <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 'var(--space-3)' }}>
                Physical Justification
              </div>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 1.7 }}>
                K=3 achieves a higher Silhouette score ({fmtMetric(k3Model?.silhouette_score ?? 0.3485, 4)}) by merging Winter and Post-Monsoon into a single cluster, lowering seasonal alignment (ARI drops from {fmtMetric(pm?.ari_season ?? 0.5937, 4)} to {fmtMetric(k3Model?.ari_season ?? 0.5213, 4)}). K=4 separates all four regional circulation regimes with zero direct Winter–Monsoon transitions. ARI and NMI measure calendar seasonal alignment rather than ground-truth classification accuracy.
              </p>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginTop: 'var(--space-3)', lineHeight: 1.7 }}>
                <strong style={{ color: 'var(--text-primary)', fontWeight: 600 }}>Approach B qualification:</strong>{' '}
                Silhouette = <span className="mono">0.0628</span> at K=4. Subtracting monthly climatology removes the seasonal cycle and disperses variance (EOF1 = 16.7%); Approach B is retained as an exploratory intra-seasonal decomposition rather than a synoptic regime model.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Clustering comparison figure */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">192-Experiment Clustering Metrics Overview</div>
          <div className="panel-subtitle">
            {all.length} experiments · 2 approaches × 4 algorithms × 4 PCA truncations × 6 K values
          </div>
        </div>
        <div className="panel-body" style={{ padding: 'var(--space-4)' }}>
          <img
            src={figureUrl('clustering', '01_clustering_metrics_comparison_2021_2025.png')}
            alt="Clustering metrics comparison"
            style={{ width: '100%', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-hairline)' }}
            onError={(e) => { e.target.style.display = 'none' }}
          />
        </div>
      </div>

      {/* PCA figure */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">PCA Scree and EOF Spatial Patterns</div>
        </div>
        <div className="panel-body" style={{ padding: 'var(--space-4)' }}>
          <img
            src={figureUrl('pca', '01_pca_scree_and_cumulative_variance_2021_2025.png')}
            alt="PCA scree and cumulative variance"
            style={{ width: '100%', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-hairline)' }}
            onError={(e) => { e.target.style.display = 'none' }}
          />
        </div>
      </div>

      {/* Top 12 Approach A experiments */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">Top 12 Approach A Experiments by Seasonal ARI</div>
          <div className="panel-subtitle">Sorted by seasonal alignment benchmark (ARI)</div>
        </div>
        <div className="panel-body--flush">
          <table className="data-table">
            <thead>
              <tr>
                <th>Experiment identifier</th>
                <th>K</th>
                <th>PCs</th>
                <th>Silhouette</th>
                <th>Davies–Bouldin</th>
                <th>Seasonal ARI</th>
              </tr>
            </thead>
            <tbody>
              {all
                .filter(e => e.anomaly_approach === 'Approach_A')
                .sort((a, b) => (b.ari_season ?? 0) - (a.ari_season ?? 0))
                .slice(0, 12)
                .map((e) => {
                  const isSelected = e.experiment_id === pm?.experiment_id || (e.k_clusters === 4 && e.n_components === 12 && e.algorithm === 'K-Means')
                  return (
                    <tr key={e.experiment_id} style={isSelected ? { background: 'var(--teal-100)' } : undefined}>
                      <td>
                        <span className="mono">{e.experiment_id}</span>
                        {isSelected && (
                          <span className="tag tag-teal" style={{ marginLeft: 'var(--space-2)' }}>Selected</span>
                        )}
                      </td>
                      <td className="mono">{e.k_clusters}</td>
                      <td className="mono">{e.n_components}</td>
                      <td className="mono">{fmtMetric(e.silhouette_score, 4)}</td>
                      <td className="mono">{fmtMetric(e.davies_bouldin, 4)}</td>
                      <td className="mono" style={{ fontWeight: 600, color: 'var(--teal-700)' }}>
                        {fmtMetric(e.ari_season, 4)}
                      </td>
                    </tr>
                  )
                })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
