import React from 'react'
import { motion } from 'framer-motion'

export default function CapabilitiesSection() {
  return (
    <section id="capabilities" className="relative overflow-hidden border-b border-[#0D1F1A]/10 bg-white py-24 sm:py-32">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute right-[10%] top-16 h-[380px] w-[380px] rounded-full bg-[#0F9D7A]/[0.06] blur-[110px]"
      />
      <div className="relative mx-auto max-w-7xl px-5 sm:px-8">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.3 }}
          transition={{ duration: 0.65 }}
          className="flex flex-col justify-between gap-6 md:flex-row md:items-end"
        >
          <div className="max-w-2xl">
            <span className="text-xs font-bold uppercase tracking-[0.22em] text-[#0F9D7A]">
              Workspace &amp; Security
            </span>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-[#0D1F1A] sm:text-5xl">
              Built for real sessions, not one-off demos.
            </h2>
          </div>
          <p className="max-w-sm text-sm leading-relaxed text-[#0D1F1A]/70">
            Persistent conversation threads, live document telemetry, and isolated
            authentication out of the box.
          </p>
        </motion.div>

        <div className="mt-14 grid gap-6 lg:grid-cols-3">
          {/* Card 1: Persistent Chat Sessions */}
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.25 }}
            transition={{ duration: 0.6 }}
            whileHover={{ y: -4 }}
            className="flex flex-col justify-between rounded-[2rem] border border-[#0D1F1A]/12 bg-white/70 p-7 shadow-[0_20px_50px_rgba(13,31,26,0.05)] backdrop-blur-2xl transition-all hover:border-[#0F9D7A]/35 hover:shadow-[0_28px_70px_rgba(13,31,26,0.09)]"
          >
            <div>
              <div className="text-xs font-bold uppercase tracking-widest text-[#0F9D7A]">
                Chat Sessions
              </div>
              <h3 className="mt-2 text-xl font-bold text-[#0D1F1A]">
                Persistent Memory &amp; Citations
              </h3>
              <p className="mt-2.5 text-sm leading-relaxed text-[#0D1F1A]/70">
                Every question, answer, retrieved source chunk, and confidence score is
                saved in MongoDB so you can resume any thread.
              </p>
            </div>

            <div className="mt-6 space-y-2.5 rounded-2xl border border-[#0D1F1A]/10 bg-[#0D1F1A]/[0.02] p-4">
              {[
                { q: 'What are the SLA uptime guarantees?', conf: '0.95' },
                { q: 'List penalty clauses for late delivery.', conf: '0.91' },
              ].map((row, idx) => (
                <motion.div
                  key={row.q}
                  animate={{ x: [0, 3, 0] }}
                  transition={{ duration: 3 + idx, repeat: Infinity, ease: 'easeInOut' }}
                  className="flex items-center justify-between gap-2 rounded-xl border border-[#0D1F1A]/10 bg-white px-3 py-2 text-xs"
                >
                  <span className="truncate font-medium text-[#0D1F1A]">{row.q}</span>
                  <span className="shrink-0 font-bold text-[#0F9D7A]">{row.conf}</span>
                </motion.div>
              ))}
            </div>
          </motion.div>

          {/* Card 2: Document Library & Stats */}
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.25 }}
            transition={{ duration: 0.6, delay: 0.08 }}
            whileHover={{ y: -4 }}
            className="flex flex-col justify-between rounded-[2rem] border border-[#0D1F1A]/12 bg-white/70 p-7 shadow-[0_20px_50px_rgba(13,31,26,0.05)] backdrop-blur-2xl transition-all hover:border-[#0F9D7A]/35 hover:shadow-[0_28px_70px_rgba(13,31,26,0.09)]"
          >
            <div>
              <div className="text-xs font-bold uppercase tracking-widest text-[#0F9D7A]">
                Document Library
              </div>
              <h3 className="mt-2 text-xl font-bold text-[#0D1F1A]">
                Inspect, Re-index &amp; Clean Delete
              </h3>
              <p className="mt-2.5 text-sm leading-relaxed text-[#0D1F1A]/70">
                View chunk and embedding counts per file, inspect metadata, or delete a
                document to purge its file, records, and vectors together.
              </p>
            </div>

            <div className="mt-6 grid grid-cols-2 gap-3 rounded-2xl border border-[#0D1F1A]/10 bg-[#0D1F1A]/[0.02] p-4">
              <div className="rounded-xl border border-[#0D1F1A]/10 bg-white p-3">
                <div className="text-[11px] font-medium text-[#0D1F1A]/60">Indexed Chunks</div>
                <motion.div
                  animate={{ opacity: [0.75, 1, 0.75] }}
                  transition={{ duration: 2.5, repeat: Infinity }}
                  className="mt-1 text-2xl font-bold text-[#0D1F1A]"
                >
                  1,284
                </motion.div>
              </div>
              <div className="rounded-xl border border-[#0F9D7A]/25 bg-white p-3">
                <div className="text-[11px] font-medium text-[#0D1F1A]/60">Vector Sync</div>
                <div className="mt-1 text-2xl font-bold text-[#0F9D7A]">100%</div>
              </div>
            </div>
          </motion.div>

          {/* Card 3: Authentication & Isolation */}
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.25 }}
            transition={{ duration: 0.6, delay: 0.16 }}
            whileHover={{ y: -4 }}
            className="flex flex-col justify-between rounded-[2rem] border border-[#0D1F1A]/12 bg-white/70 p-7 shadow-[0_20px_50px_rgba(13,31,26,0.05)] backdrop-blur-2xl transition-all hover:border-[#0F9D7A]/35 hover:shadow-[0_28px_70px_rgba(13,31,26,0.09)]"
          >
            <div>
              <div className="text-xs font-bold uppercase tracking-widest text-[#0F9D7A]">
                Authentication
              </div>
              <h3 className="mt-2 text-xl font-bold text-[#0D1F1A]">
                Email, Google OAuth &amp; Per-User Vectors
              </h3>
              <p className="mt-2.5 text-sm leading-relaxed text-[#0D1F1A]/70">
                Sign in with bcrypt + JWT cookies or Google OAuth. Vector queries filter
                strictly by your user namespace.
              </p>
            </div>

            <div className="mt-6 flex flex-wrap gap-2 rounded-2xl border border-[#0D1F1A]/10 bg-[#0D1F1A]/[0.02] p-4">
              {['JWT HttpOnly Cookie', 'Google OAuth 2.0', 'bcrypt Hashing', 'User Vector Filter'].map(
                (tag, idx) => (
                  <span
                    key={tag}
                    className={`rounded-full border px-3 py-1 text-xs font-semibold ${
                      idx % 2 === 0
                        ? 'border-[#0D1F1A]/15 bg-white text-[#0D1F1A]'
                        : 'border-[#0F9D7A]/30 bg-[#0F9D7A]/10 text-[#0F9D7A]'
                    }`}
                  >
                    {tag}
                  </span>
                )
              )}
            </div>
          </motion.div>
        </div>
      </div>
    </section>
  )
}
