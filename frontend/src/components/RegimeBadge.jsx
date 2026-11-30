// src/components/RegimeBadge.jsx
import { REGIME_META } from '../utils/regimes'

// Accessible foreground ink pairings on light regime badge backgrounds (>= 4.5:1)
const BADGE_INK = {
  0: '#0f766e',
  1: '#0e7490',
  2: '#4338ca',
  3: '#92400e',
}

export default function RegimeBadge({ id, size = 'md' }) {
  const meta = REGIME_META[id]
  if (!meta) return null

  const pad = size === 'sm' ? '3px 8px' : '4px 10px'
  const dotSize = size === 'sm' ? 6 : 8

  return (
    <span
      className="regime-badge"
      style={{
        background: meta.bgColor,
        color: BADGE_INK[id] ?? meta.color,
        padding: pad,
      }}
    >
      <span
        className="regime-badge-dot"
        style={{ background: meta.color, width: dotSize, height: dotSize }}
        aria-hidden="true"
      />
      <span>{meta.name}</span>
    </span>
  )
}
