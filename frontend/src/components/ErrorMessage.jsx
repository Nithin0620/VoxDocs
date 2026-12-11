import React from 'react'

// Displays a user-friendly error message
export default function ErrorMessage({ error }) {
  return (
    <div className="rounded-2xl border border-rose-500/25 bg-rose-50/90 px-4 py-3.5 text-rose-900 shadow-sm backdrop-blur-xl">
      <div className="flex items-center gap-2">
        <span className="h-2 w-2 rounded-full bg-rose-500" />
        <strong className="text-xs font-bold uppercase tracking-[0.18em] text-rose-700">Error</strong>
      </div>
      <div className="mt-1 text-sm font-medium">{String(error)}</div>
    </div>
  )
}
