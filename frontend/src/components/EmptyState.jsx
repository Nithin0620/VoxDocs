import React from 'react'

// Generic empty state used when lists or panels are empty
export default function EmptyState({ title = 'No items', description = '', action = null }) {
  return (
    <div className="rounded-[1.75rem] border border-dashed border-[#0D1F1A]/15 bg-white/60 p-8 text-center backdrop-blur-xl">
      <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-2xl border border-[#0D1F1A]/10 bg-[#0F9D7A]/10 text-[#0F9D7A]">
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
          <rect x="4" y="9" width="2.5" height="6" rx="1.2" fill="currentColor" stroke="none" />
          <rect x="10.75" y="5" width="2.5" height="14" rx="1.2" fill="currentColor" stroke="none" />
          <rect x="17.5" y="8" width="2.5" height="8" rx="1.2" fill="currentColor" stroke="none" />
        </svg>
      </div>
      <div className="text-base font-bold text-[#0D1F1A]">{title}</div>
      {description && <div className="mx-auto mt-1.5 max-w-sm text-sm text-[#0D1F1A]/60">{description}</div>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}
