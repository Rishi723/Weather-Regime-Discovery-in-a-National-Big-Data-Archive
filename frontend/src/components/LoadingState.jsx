// src/components/LoadingState.jsx
import { AlertTriangle, Inbox } from 'lucide-react'

export function LoadingState({ message = 'Loading data' }) {
  return (
    <div className="state-loading" role="status" aria-live="polite">
      <div className="spinner" aria-hidden="true" />
      <span>{message}</span>
    </div>
  )
}

export function ErrorState({ message }) {
  return (
    <div className="state-error" role="alert">
      <AlertTriangle size={20} strokeWidth={1.5} aria-hidden="true" />
      <span>{message || 'Failed to load data from the research API.'}</span>
      <span className="state-hint">
        Verify that the FastAPI backend service is active and reachable.
      </span>
    </div>
  )
}

export function EmptyState({ message = 'No data available for this selection.' }) {
  return (
    <div className="state-empty">
      <Inbox size={20} strokeWidth={1.5} aria-hidden="true" />
      <span>{message}</span>
    </div>
  )
}
