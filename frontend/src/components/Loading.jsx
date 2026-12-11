import React from 'react'
import { motion } from 'framer-motion'

// Animated acoustic waveform loading indicator
export default function Loading({ message = 'Loading...' }) {
  const bars = [0.45, 0.9, 0.6, 1, 0.55]
  return (
    <div className="flex min-h-[42vh] items-center justify-center p-6 text-center text-[#0D1F1A]">
      <motion.div
        initial={{ opacity: 0, scale: 0.96 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.35 }}
        className="rounded-[1.75rem] border border-[#0D1F1A]/12 bg-white/80 px-8 py-6 shadow-[0_24px_60px_rgba(13,31,26,0.08)] backdrop-blur-2xl"
      >
        <div className="mx-auto mb-3 flex h-10 items-end justify-center gap-1.5">
          {bars.map((h, idx) => (
            <motion.span
              key={idx}
              animate={{ height: [`${h * 35}%`, `${h * 100}%`, `${h * 35}%`] }}
              transition={{
                duration: 0.9,
                repeat: Infinity,
                ease: 'easeInOut',
                delay: idx * 0.1,
              }}
              className={`w-1.5 rounded-full ${idx % 2 === 0 ? 'bg-[#0D1F1A]' : 'bg-[#0F9D7A]'}`}
            />
          ))}
        </div>
        <div className="text-sm font-semibold tracking-tight text-[#0D1F1A]/80">{message}</div>
      </motion.div>
    </div>
  )
}
