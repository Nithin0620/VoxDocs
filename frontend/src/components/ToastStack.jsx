import React from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { useAuth } from '../context/AuthContext'

const toastStyles = {
  success: 'border-[#0F9D7A]/35 bg-white/90 text-[#0D1F1A]',
  info: 'border-[#0D1F1A]/15 bg-white/90 text-[#0D1F1A]',
  error: 'border-rose-500/30 bg-rose-50/95 text-rose-950',
  warning: 'border-amber-500/30 bg-amber-50/95 text-amber-950',
}

const dotStyles = {
  success: 'bg-[#0F9D7A]',
  info: 'bg-[#0D1F1A]',
  error: 'bg-rose-500',
  warning: 'bg-amber-500',
}

export default function ToastStack() {
  const { toasts, removeToast } = useAuth()

  return (
    <div className="pointer-events-none fixed right-4 top-4 z-50 flex w-full max-w-sm flex-col gap-3 px-4 sm:px-0">
      <AnimatePresence>
        {toasts.map(toast => (
          <motion.div
            key={toast.id}
            initial={{ opacity: 0, y: -12, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -10, scale: 0.96 }}
            transition={{ duration: 0.25 }}
            className={`pointer-events-auto rounded-2xl border px-4 py-3.5 shadow-[0_18px_45px_rgba(13,31,26,0.12)] backdrop-blur-2xl ${toastStyles[toast.type] || toastStyles.info}`}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-start gap-2.5">
                <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${dotStyles[toast.type] || dotStyles.info}`} />
                <div>
                  <div className="text-sm font-bold">{toast.title}</div>
                  <div className="mt-0.5 text-xs leading-relaxed opacity-80">{toast.message}</div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => removeToast(toast.id)}
                className="rounded-full px-2 py-0.5 text-sm font-semibold opacity-60 transition hover:bg-[#0D1F1A]/10 hover:opacity-100"
              >
                ×
              </button>
            </div>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  )
}
