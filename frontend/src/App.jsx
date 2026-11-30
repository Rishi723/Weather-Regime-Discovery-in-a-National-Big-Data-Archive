// src/App.jsx
import { lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import { LoadingState } from './components/LoadingState'

const Dashboard   = lazy(() => import('./pages/Dashboard'))
const MapPage     = lazy(() => import('./pages/MapPage'))
const Explorer    = lazy(() => import('./pages/Explorer'))
const Analytics   = lazy(() => import('./pages/Analytics'))
const Transitions = lazy(() => import('./pages/Transitions'))
const Performance = lazy(() => import('./pages/Performance'))

function RouteFallback() {
  return <LoadingState message="Loading analysis view" />
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route
            path="/dashboard"
            element={<Suspense fallback={<RouteFallback />}><Dashboard /></Suspense>}
          />
          <Route
            path="/map"
            element={<Suspense fallback={<RouteFallback />}><MapPage /></Suspense>}
          />
          <Route
            path="/explorer"
            element={<Suspense fallback={<RouteFallback />}><Explorer /></Suspense>}
          />
          <Route
            path="/analytics"
            element={<Suspense fallback={<RouteFallback />}><Analytics /></Suspense>}
          />
          <Route
            path="/transitions"
            element={<Suspense fallback={<RouteFallback />}><Transitions /></Suspense>}
          />
          <Route
            path="/performance"
            element={<Suspense fallback={<RouteFallback />}><Performance /></Suspense>}
          />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
