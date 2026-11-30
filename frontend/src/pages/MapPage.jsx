// src/pages/MapPage.jsx
// Interactive composite raster visualization of the 125x121 Indian domain grid.
import { useState, useRef, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getComposite, figureUrl } from '../services/api'
import { REGIME_META, VARIABLE_META } from '../utils/regimes'
import { LoadingState, ErrorState } from '../components/LoadingState'
import RegimeBadge from '../components/RegimeBadge'

// Accessible foreground ink for light-surface regime buttons
const REGIME_INK = {
  0: '#0f766e',
  1: '#0e7490',
  2: '#4338ca',
  3: '#92400e',
}

function tempToColor(val, vmin, vmax) {
  const range = vmax - vmin || 1
  const t = Math.max(0, Math.min(1, (val - vmin) / range))
  if (t < 0.5) {
    const f = t * 2
    return [Math.round(30 + f * 225), Math.round(100 + f * 155), Math.round(255 - f * 55)]
  }
  const f = (t - 0.5) * 2
  return [255, Math.round(255 - f * 200), Math.round(200 - f * 200)]
}

function precipToColor(val, vmin, vmax) {
  const range = vmax - vmin || 1
  const t = Math.max(0, Math.min(1, (val - vmin) / range))
  return [
    Math.round(255 - t * 220),
    Math.round(255 - t * 100),
    Math.round(255 - t * 60),
  ]
}

function anomalyToColor(val, vmin, vmax) {
  const absMax = Math.max(Math.abs(vmin), Math.abs(vmax)) || 1
  const tClamped = Math.max(-1, Math.min(1, val / absMax))
  if (tClamped < 0) {
    const f = -tClamped
    return [Math.round(255 - f * 200), Math.round(255 - f * 155), 255]
  }
  const f = tClamped
  return [255, Math.round(255 - f * 200), Math.round(255 - f * 200)]
}

function getColorForPixel(val, vmin, vmax, variable, isAnomaly) {
  if (isAnomaly) return anomalyToColor(val, vmin, vmax)
  if (variable.includes('precipitation')) return precipToColor(val, vmin, vmax)
  return tempToColor(val, vmin, vmax)
}

function CompositeCanvas({ grid, lats, lons, variable, isAnomaly, onHoverCell }) {
  const canvasRef = useRef(null)

  useEffect(() => {
    if (!grid || !canvasRef.current) return
    const canvas = canvasRef.current
    const nLat = grid.length
    const nLon = grid[0]?.length ?? 0
    if (!nLat || !nLon) return

    canvas.width = nLon
    canvas.height = nLat

    const ctx = canvas.getContext('2d')
    const imageData = ctx.createImageData(nLon, nLat)

    let vmin = Infinity
    let vmax = -Infinity
    for (let i = 0; i < nLat; i++) {
      for (let j = 0; j < nLon; j++) {
        const v = grid[i][j]
        if (v < vmin) vmin = v
        if (v > vmax) vmax = v
      }
    }

    for (let i = 0; i < nLat; i++) {
      for (let j = 0; j < nLon; j++) {
        const val = grid[i][j]
        const [r, g, b] = getColorForPixel(val, vmin, vmax, variable, isAnomaly)
        const idx = ((nLat - 1 - i) * nLon + j) * 4
        imageData.data[idx] = r
        imageData.data[idx + 1] = g
        imageData.data[idx + 2] = b
        imageData.data[idx + 3] = 240
      }
    }
    ctx.putImageData(imageData, 0, 0)
  }, [grid, variable, isAnomaly])

  function handlePointerMove(e) {
    if (!grid || !canvasRef.current || !onHoverCell) return
    const rect = canvasRef.current.getBoundingClientRect()
    const nLat = grid.length
    const nLon = grid[0]?.length ?? 0
    if (!nLat || !nLon || rect.width <= 0 || rect.height <= 0) return

    const col = Math.max(0, Math.min(nLon - 1, Math.floor(((e.clientX - rect.left) / rect.width) * nLon)))
    const row = Math.max(0, Math.min(nLat - 1, Math.floor(((e.clientY - rect.top) / rect.height) * nLat)))
    const i = nLat - 1 - row
    onHoverCell({
      lat: lats[i] ?? null,
      lon: lons[col] ?? null,
      value: grid[i]?.[col] ?? null,
    })
  }

  return (
    <canvas
      ref={canvasRef}
      onMouseMove={handlePointerMove}
      onMouseLeave={() => onHoverCell?.(null)}
      aria-label="Spatial composite grid visualization"
      style={{
        width: '100%',
        height: '100%',
        display: 'block',
        imageRendering: 'pixelated',
        borderRadius: 'var(--radius-sm)',
        cursor: 'crosshair',
      }}
    />
  )
}

function ColorLegend({ vmin, vmax, variable, isAnomaly, unit, hoveredCell }) {
  return (
    <div style={{
      padding: 'var(--space-4) var(--space-5)',
      borderTop: '1px solid var(--border-hairline)',
      background: 'var(--surface-card)',
      display: 'flex',
      flexDirection: 'column',
      gap: 'var(--space-2)',
    }}>
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: 'var(--space-2)',
      }}>
        <span style={{ fontSize: 'var(--text-xs)', fontWeight: 500, color: 'var(--text-secondary)' }}>
          {VARIABLE_META[variable]?.label ?? variable} · <span className="mono">{unit}</span>
        </span>
        <span className="mono" style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
          {hoveredCell && hoveredCell.value != null
            ? `${hoveredCell.lat?.toFixed(2)}°N, ${hoveredCell.lon?.toFixed(2)}°E → ${hoveredCell.value.toFixed(2)} ${unit}`
            : 'Hover grid for cell coordinate readout'}
        </span>
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
        <span className="mono" style={{ color: 'var(--text-secondary)' }}>{vmin.toFixed(1)}</span>
        <div style={{
          flex: 1,
          height: 10,
          borderRadius: 4,
          border: '1px solid var(--border-hairline)',
          background: isAnomaly
            ? 'linear-gradient(to right, #3b82f6, #ffffff, #ef4444)'
            : variable.includes('precip')
              ? 'linear-gradient(to right, #f1f5f9, #0d9488, #0369a1)'
              : 'linear-gradient(to right, #1e40af, #ffffff, #dc2626)',
        }} />
        <span className="mono" style={{ color: 'var(--text-secondary)' }}>{vmax.toFixed(1)}</span>
      </div>
    </div>
  )
}

const VARIABLES = Object.keys(VARIABLE_META)

export default function MapPage() {
  const [selectedRegime, setSelectedRegime] = useState(1)
  const [selectedVar, setSelectedVar] = useState('precipitation_total_mm')
  const [displayMode, setDisplayMode] = useState('anomaly')
  const [hoveredCell, setHoveredCell] = useState(null)

  const { data: composite, isLoading, error } = useQuery({
    queryKey: ['composite', selectedRegime],
    queryFn: () => getComposite(selectedRegime),
    staleTime: 10 * 60 * 1000,
  })

  const grid = composite?.variables?.[selectedVar]?.[displayMode === 'anomaly' ? 'anomaly' : 'absolute'] ?? null
  const unit = composite?.variables?.[selectedVar]?.unit ?? ''
  const lats = composite?.lats ?? []
  const lons = composite?.lons ?? []

  let vmin = 0
  let vmax = 1
  if (grid && grid.length) {
    vmin = Infinity
    vmax = -Infinity
    for (let i = 0; i < grid.length; i++) {
      for (let j = 0; j < grid[i].length; j++) {
        const v = grid[i][j]
        if (v < vmin) vmin = v
        if (v > vmax) vmax = v
      }
    }
  }

  return (
    <div className="stack">
      {/* Map controls */}
      <div className="panel">
        <div className="panel-body" style={{ padding: 'var(--space-4) var(--space-5)' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-5)', alignItems: 'flex-end' }}>
            <div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginBottom: 6, fontWeight: 500 }}>
                Weather regime
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                {[0, 1, 2, 3].map(id => {
                  const active = selectedRegime === id
                  return (
                    <button
                      key={id}
                      type="button"
                      onClick={() => setSelectedRegime(id)}
                      className="btn btn-sm"
                      style={{
                        background: active ? REGIME_META[id].bgColor : 'var(--surface-card)',
                        color: active ? REGIME_INK[id] : 'var(--text-secondary)',
                        borderColor: active ? REGIME_META[id].color : 'var(--border-strong)',
                        fontWeight: active ? 600 : 500,
                      }}
                    >
                      <span
                        className="regime-badge-dot"
                        style={{ background: REGIME_META[id].color, width: 7, height: 7 }}
                        aria-hidden="true"
                      />
                      <span>{REGIME_META[id].shortName}</span>
                    </button>
                  )
                })}
              </div>
            </div>

            <div>
              <label
                htmlFor="map-variable-select"
                style={{ display: 'block', fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginBottom: 6, fontWeight: 500 }}
              >
                Variable
              </label>
              <select
                id="map-variable-select"
                className="field-select"
                value={selectedVar}
                onChange={e => setSelectedVar(e.target.value)}
              >
                {VARIABLES.map(v => (
                  <option key={v} value={v}>{VARIABLE_META[v].label}</option>
                ))}
              </select>
            </div>

            <div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginBottom: 6, fontWeight: 500 }}>
                Display mode
              </div>
              <div style={{ display: 'flex', gap: 'var(--space-1)' }}>
                {['absolute', 'anomaly'].map(m => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setDisplayMode(m)}
                    className="btn btn-sm"
                    style={{
                      background: displayMode === m ? 'var(--navy-800)' : 'var(--surface-card)',
                      color: displayMode === m ? '#ffffff' : 'var(--text-secondary)',
                      borderColor: displayMode === m ? 'var(--navy-700)' : 'var(--border-strong)',
                      textTransform: 'capitalize',
                    }}
                  >
                    {m}
                  </button>
                ))}
              </div>
            </div>

            <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <RegimeBadge id={selectedRegime} />
              <span className="mono" style={{ color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>
                {REGIME_META[selectedRegime]?.months}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Atlas-style composite raster view */}
      <div className="panel panel--keybar" style={{ borderLeftColor: REGIME_META[selectedRegime]?.color }}>
        <div className="panel-header">
          <div className="panel-header-main">
            <div className="panel-title">
              {displayMode === 'anomaly' ? 'Anomaly Composite' : 'Absolute Composite'} —{' '}
              {VARIABLE_META[selectedVar]?.label}
            </div>
            <div className="panel-subtitle">
              India domain · 125 × 121 grid · 0.25° resolution
              {lats.length ? ` · ${Math.min(...lats).toFixed(1)}°N–${Math.max(...lats).toFixed(1)}°N, ${Math.min(...lons).toFixed(1)}°E–${Math.max(...lons).toFixed(1)}°E` : ''}
            </div>
          </div>
          <span className="tag mono">SIH26069 · ERA5</span>
        </div>

        {isLoading && <LoadingState message="Loading composite data" />}
        {error && <ErrorState message={error.message} />}

        {!isLoading && !error && grid && (
          <>
            <div style={{
              padding: 'var(--space-5)',
              background: 'var(--surface-raised)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 'var(--space-2)',
            }}>
              <div style={{
                display: 'flex',
                alignItems: 'stretch',
                gap: 'var(--space-2)',
                width: '100%',
                maxWidth: 560,
              }}>
                <div style={{
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  padding: '2px 0',
                  color: 'var(--text-muted)',
                  flexShrink: 0,
                }} className="mono">
                  <span>37.0°N</span>
                  <span>21.5°N</span>
                  <span>6.0°N</span>
                </div>
                <div style={{
                  flex: 1,
                  aspectRatio: '121 / 125',
                  background: '#ffffff',
                  border: '1px solid var(--border-strong)',
                  borderRadius: 'var(--radius-sm)',
                  padding: 3,
                  boxShadow: 'var(--shadow-sm)',
                }}>
                  <CompositeCanvas
                    grid={grid}
                    lats={lats}
                    lons={lons}
                    variable={selectedVar}
                    isAnomaly={displayMode === 'anomaly'}
                    onHoverCell={setHoveredCell}
                  />
                </div>
              </div>
              <div style={{
                width: '100%',
                maxWidth: 560,
                paddingLeft: 48,
                display: 'flex',
                justifyContent: 'space-between',
                color: 'var(--text-muted)',
              }} className="mono">
                <span>68.0°E</span>
                <span>83.0°E</span>
                <span>98.0°E</span>
              </div>
            </div>

            <ColorLegend
              vmin={vmin}
              vmax={vmax}
              variable={selectedVar}
              isAnomaly={displayMode === 'anomaly'}
              unit={unit}
              hoveredCell={hoveredCell}
            />
          </>
        )}
      </div>

      {/* Physical description + metadata */}
      <div className="panel panel--keybar" style={{ borderLeftColor: REGIME_META[selectedRegime]?.color }}>
        <div className="panel-header">
          <div className="panel-title">Regime Physical Description</div>
        </div>
        <div className="panel-body">
          <div className="grid-2-weighted">
            <div>
              <RegimeBadge id={selectedRegime} />
              <p style={{ marginTop: 'var(--space-3)', fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', lineHeight: 'var(--leading-relaxed)' }}>
                {REGIME_META[selectedRegime]?.description}
              </p>
            </div>
            <div style={{ borderLeft: '1px solid var(--border-hairline)', paddingLeft: 'var(--space-5)' }}>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', fontWeight: 500, marginBottom: 'var(--space-2)' }}>
                Data source metadata
              </div>
              <div className="mono" style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 1.8 }}>
                Physical composite archive (.npz)<br />
                Model: Approach_A_KMeans_K4<br />
                Regime {selectedRegime} of 4<br />
                Grid: {lats.length} × {lons.length} cells<br />
                Mode: {displayMode}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Pre-rendered composite figure */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">Published Composite Figure</div>
          <div className="panel-subtitle">Physical composites · all four regimes</div>
        </div>
        <div className="panel-body" style={{ padding: 'var(--space-4)' }}>
          <img
            src={figureUrl('clustering', '05_composites_Approach_A_KMeans_K4.png')}
            alt="Physical composites for all four regimes"
            style={{ width: '100%', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-hairline)' }}
            onError={(e) => { e.target.style.display = 'none' }}
          />
        </div>
      </div>
    </div>
  )
}
