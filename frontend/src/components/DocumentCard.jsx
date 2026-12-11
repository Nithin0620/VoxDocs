import React from 'react'
import { motion } from 'framer-motion'

// Glassmorphic card showing brief document metadata
export default function DocumentCard({ doc, onOpen, isSelected = false }) {
  return (
    <motion.div
      whileHover={{ y: -2 }}
      transition={{ duration: 0.2 }}
      onClick={() => onOpen(doc.id)}
      role="button"
      tabIndex={0}
      onKeyDown={e => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault()
          onOpen(doc.id)
        }
      }}
      className={`group cursor-pointer rounded-2xl border p-4 transition-all backdrop-blur-xl ${
        isSelected
          ? 'border-[#0F9D7A] bg-[#0F9D7A]/[0.06] shadow-[0_14px_34px_rgba(15,157,122,0.12)]'
          : 'border-[#0D1F1A]/10 bg-white/75 shadow-[0_10px_28px_rgba(13,31,26,0.04)] hover:border-[#0F9D7A]/40 hover:bg-white'
      }`}
    >
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span
              className={`h-2 w-2 shrink-0 rounded-full ${
                isSelected ? 'bg-[#0F9D7A]' : 'bg-[#0D1F1A]/30 group-hover:bg-[#0F9D7A]'
              }`}
            />
            <div className="truncate text-sm font-bold text-[#0D1F1A]">{doc.filename}</div>
          </div>
          <div className="mt-1 pl-4 text-xs text-[#0D1F1A]/55">
            {doc.uploaded_at ? new Date(doc.uploaded_at).toLocaleString() : 'Indexed PDF'}
          </div>
        </div>

        <button
          type="button"
          onClick={e => {
            e.stopPropagation()
            onOpen(doc.id)
          }}
          className={`shrink-0 rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
            isSelected
              ? 'bg-[#0D1F1A] text-white'
              : 'border border-[#0D1F1A]/12 bg-white text-[#0D1F1A] group-hover:border-[#0F9D7A] group-hover:text-[#0F9D7A]'
          }`}
        >
          Inspect
        </button>
      </div>
    </motion.div>
  )
}
