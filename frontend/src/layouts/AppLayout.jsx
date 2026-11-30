// src/layouts/AppLayout.jsx
import { Outlet, NavLink, useLocation } from 'react-router-dom'
import {
  LayoutDashboard, Map, CalendarSearch, BarChart2,
  ArrowLeftRight, TrendingUp, Wind,
} from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { getHealth } from '../services/api'

const NAV = [
  { to: '/dashboard',   icon: LayoutDashboard, label: 'Research Dashboard' },
  { to: '/map',         icon: Map,             label: 'Interactive Map' },
  { to: '/explorer',    icon: CalendarSearch,  label: 'Daily Explorer' },
  { to: '/analytics',   icon: BarChart2,       label: 'Regime Analytics' },
  { to: '/transitions', icon: ArrowLeftRight,  label: 'Transition Analysis' },
  { to: '/performance', icon: TrendingUp,      label: 'Model Performance' },
]

const PAGE_META = {
  '/dashboard':   { title: 'Research Dashboard',      sub: 'ERA5 five-year analysis overview — 2021–2025' },
  '/map':         { title: 'Interactive Weather Map', sub: 'Physical regime composites — Approach A, K-Means K=4' },
  '/explorer':    { title: 'Daily Regime Explorer',   sub: 'Date-by-date regime assignment, 2021-01-01 to 2025-12-31' },
  '/analytics':   { title: 'Regime Analytics',        sub: 'Population, seasonal distribution, and regime characteristics' },
  '/transitions': { title: 'Transition Analysis',     sub: 'Regime persistence and daily transition probabilities' },
  '/performance': { title: 'Model Performance',       sub: 'PCA decomposition and clustering evaluation metrics' },
}

export default function AppLayout() {
  const location = useLocation()
  const meta = PAGE_META[location.pathname] ?? { title: 'SIH26069', sub: '' }

  const { data: health } = useQuery({ queryKey: ['health'], queryFn: getHealth })
  const online = health?.status === 'healthy'

  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="Primary sidebar">
        <div className="sidebar-brand">
          <div className="sidebar-brand-row">
            <Wind size={18} color="#22d3ee" strokeWidth={1.5} aria-hidden="true" />
            <span className="sidebar-brand-name">Weather Regime Discovery</span>
          </div>
          <div className="sidebar-brand-id">SIH26069 · MoES</div>
        </div>

        <nav className="sidebar-nav" aria-label="Application routes">
          <div className="sidebar-section-label">Analysis views</div>
          {NAV.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              title={label}
              className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
            >
              <Icon size={16} strokeWidth={1.5} aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <strong>ERA5 Reanalysis</strong>
          India · 6°N–37°N, 68°E–98°E<br />
          2021–2025 · 1,826 days<br />
          125×121 grid · 0.25°
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="topbar-titles">
            <h1 className="topbar-title">{meta.title}</h1>
            <div className="topbar-subtitle">{meta.sub}</div>
          </div>
          <div className="topbar-spacer" />
          <div className="topbar-status" role="status" aria-live="polite">
            <span
              className="status-dot"
              style={{ background: online ? 'var(--teal-600)' : 'var(--slate-400)' }}
              aria-hidden="true"
            />
            <span>{online ? 'API connected' : 'API unavailable'}</span>
          </div>
        </header>

        <div className="page-content">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
