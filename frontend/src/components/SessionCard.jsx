import React from 'react'
import { motion } from 'framer-motion'

// Glassmorphic card showing session summary
export default function SessionCard({ session, onOpen, onDelete, isSelected = false }) {
  return (
    <motion.div
      whileHover={{ y: -2 }}
      transition={{ duration: 0.2 }}
      className={`group rounded-2xl border p-4 transition-all backdrop-blur-xl ${
        isSelected
          ? 'border-[#0F9D7A] bg-[#0F9D7A]/[0.06] shadow-[0_14px_34px_rgba(15,157,122,0.12)]'
          : 'border-[#0D1F1A]/10 bg-white/75 shadow-[0_10px_28px_rgba(13,31,26,0.04)] hover:border-[#0F9D7A]/40 hover:bg-white'
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span
              className={`h-2 w-2 shrink-0 rounded-full ${
                isSelected ? 'bg-[#0F9D7A]' : 'bg-[#0D1F1A]/30 group-hover:bg-[#0F9D7A]'
              }`}
            />
            <div className="truncate text-sm font-bold text-[#0D1F1A]">
              {session.title || 'Untitled Session'}
            </div>
          </div>
          <div className="mt-1 pl-4 text-xs text-[#0D1F1A]/55">
            {session.created_at ? new Date(session.created_at).toLocaleString() : 'Active session'}
          </div>
        </div>
      </div>

      <div className="mt-3 flex items-center gap-2 pl-4">
        <button
          type="button"
          onClick={() => onOpen(session.id)}
          className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
            isSelected
              ? 'bg-[#0D1F1A] text-white'
              : 'border border-[#0D1F1A]/12 bg-white text-[#0D1F1A] hover:border-[#0F9D7A] hover:text-[#0F9D7A]'
          }`}
        >
          Open
        </button>
        <button
          type="button"
          onClick={() => onDelete(session.id)}
          className="rounded-full border border-rose-500/20 bg-rose-50/80 px-3 py-1.5 text-xs font-semibold text-rose-700 transition-colors hover:bg-rose-100"
        >
          Delete
        </button>
      </div>
    </motion.div>
  )
}
