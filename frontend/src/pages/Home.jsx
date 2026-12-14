import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { healthCheck, getAllDocuments, getAllSessions, getUploadStatus } from '../api'
import { useAuth } from '../context/AuthContext'
import Loading from '../components/Loading'
import ErrorMessage from '../components/ErrorMessage'

const HERO_BARS = [30, 64, 42, 88, 56, 94, 48, 76, 38, 82, 58, 44]

export default function Home() {
  const { user } = useAuth()
  const [status, setStatus] = useState(null)
  const [docsCount, setDocsCount] = useState(0)
  const [sessionsCount, setSessionsCount] = useState(0)
  const [chunksCount, setChunksCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    async function load() {
      setLoading(true)
      setError(null)
      try {
        const [healthRes, docsRes, sessionsRes, uploadRes] = await Promise.allSettled([
          healthCheck(),
          getAllDocuments(),
          getAllSessions(),
          getUploadStatus(),
        ])

        if (healthRes.status === 'fulfilled') {
          setStatus(healthRes.value)
        } else {
          throw new Error(healthRes.reason?.message || 'Failed to reach API')
        }

        if (docsRes.status === 'fulfilled' && Array.isArray(docsRes.value)) {
          setDocsCount(docsRes.value.length)
        }
        if (sessionsRes.status === 'fulfilled' && Array.isArray(sessionsRes.value)) {
          setSessionsCount(sessionsRes.value.length)
        }
        if (uploadRes.status === 'fulfilled' && uploadRes.value?.statistics) {
          const stats = uploadRes.value.statistics
          setChunksCount(stats.total_chunks ?? stats.chunks_count ?? 0)
        }
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) return <Loading message="Checking workspace telemetry..." />
  if (error) return <ErrorMessage error={error} />

  const quickActions = [
    {
      to: '/upload',
      tag: '01 · Ingest',
      title: 'Upload PDF',
      desc: 'Extract text, split into token-aware chunks, and index into your vector namespace.',
      cta: 'Upload Document',
    },
    {
      to: '/ask',
      tag: '02 · Synthesis',
      title: 'Chat',
      desc: 'Ask grounded questions with Groq, confidence scores, source citations, and saved threads.',
      cta: 'Open Chat',
    },
    {
      to: '/voice',
      tag: '03 · Acoustic',
      title: 'Voice Studio',
      desc: 'Transcribe audio with OpenAI Whisper and synthesize briefings via ElevenLabs.',
      cta: 'Launch Voice',
    },
    {
      to: '/documents',
      tag: '04 · Library',
      title: 'Document Library',
      desc: 'Search, inspect, preview, re-index, or remove the PDFs in your workspace.',
      cta: 'Open Library',
    },
  ]

  return (
    <div className="space-y-8">
      {/* Deep Forest Glass Welcome Banner */}
      <motion.section
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="relative overflow-hidden rounded-[2.25rem] border border-[#0D1F1A]/15 bg-[#0D1F1A] p-7 text-white shadow-[0_28px_80px_rgba(13,31,26,0.16)] sm:p-10"
      >
        <img
          src="/images/footer-bg.jpg"
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-50"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 bg-gradient-to-br from-[#0D1F1A]/90 via-[#0D1F1A]/75 to-[#0D1F1A]/95"
        />

        <div className="relative z-10 flex flex-col justify-between gap-8 lg:flex-row lg:items-center">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#0F9D7A]/40 bg-[#0F9D7A]/15 px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.2em] text-[#0F9D7A]">
              <span className="h-1.5 w-1.5 rounded-full bg-[#0F9D7A]" />
              {status ? `${status.name} · v${status.version}` : 'VoxDocs Workspace'}
            </div>
            <h1 className="mt-4 text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Welcome back{user?.name ? `, ${user.name.split(' ')[0]}` : ''}.
            </h1>
            <p className="mt-2.5 text-sm leading-relaxed text-white/70 sm:text-base">
              Your private acoustic RAG workspace is online. Upload PDFs, query semantic
              vectors, or synthesize spoken briefings in seconds.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link
                to="/upload"
                className="rounded-full bg-[#0F9D7A] px-6 py-2.5 text-xs font-bold uppercase tracking-wider text-white shadow-lg transition hover:-translate-y-0.5 hover:bg-white hover:text-[#0D1F1A]"
              >
                + Upload PDF
              </Link>
              <Link
                to="/ask"
                className="rounded-full border border-white/25 bg-white/10 px-6 py-2.5 text-xs font-bold uppercase tracking-wider text-white backdrop-blur-md transition hover:border-[#0F9D7A] hover:text-[#0F9D7A]"
              >
                Ask a Question
              </Link>
            </div>
          </div>

          {/* Live Acoustic Telemetry Card */}
          <div className="w-full max-w-xs shrink-0 rounded-2xl border border-white/15 bg-white/[0.07] p-5 backdrop-blur-2xl">
            <div className="flex items-center justify-between text-xs font-bold uppercase tracking-wider text-white/75">
              <span>API Status</span>
              <span className="rounded-full bg-[#0F9D7A]/20 px-2.5 py-0.5 text-[10px] text-[#0F9D7A]">
                {status?.status || 'Healthy'}
              </span>
            </div>

            <div className="mt-4 flex h-10 items-end justify-between gap-1.5">
              {HERO_BARS.map((h, idx) => (
                <motion.span
                  key={idx}
                  animate={{ height: [`${h * 0.4}%`, `${h}%`, `${h * 0.45}%`] }}
                  transition={{
                    duration: 1.0 + (idx % 4) * 0.16,
                    repeat: Infinity,
                    ease: 'easeInOut',
                    delay: idx * 0.04,
                  }}
                  className={`w-full rounded-full ${idx % 3 === 0 ? 'bg-[#0F9D7A]' : 'bg-white/75'}`}
                />
              ))}
            </div>

            <div className="mt-4 grid grid-cols-3 gap-2 border-t border-white/15 pt-3 text-center">
              <div>
                <div className="text-lg font-bold text-white">{docsCount}</div>
                <div className="text-[10px] uppercase tracking-wider text-white/55">Docs</div>
              </div>
              <div>
                <div className="text-lg font-bold text-[#0F9D7A]">{chunksCount}</div>
                <div className="text-[10px] uppercase tracking-wider text-white/55">Chunks</div>
              </div>
              <div>
                <div className="text-lg font-bold text-white">{sessionsCount}</div>
                <div className="text-[10px] uppercase tracking-wider text-white/55">Sessions</div>
              </div>
            </div>
          </div>
        </div>
      </motion.section>

      {docsCount === 0 && (
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex flex-col items-start justify-between gap-4 rounded-[1.75rem] border border-[#0F9D7A]/30 bg-[#0F9D7A]/[0.07] p-5 sm:flex-row sm:items-center sm:p-6"
        >
          <div>
            <div className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
              Start here
            </div>
            <div className="mt-1 text-base font-bold text-[#0D1F1A]">
              Upload your first PDF to unlock grounded answers.
            </div>
            <p className="mt-1 text-sm text-[#0D1F1A]/65">
              Chat, citations, and voice playback all run against your private document library.
            </p>
          </div>
          <Link
            to="/upload"
            className="shrink-0 rounded-full bg-[#0D1F1A] px-6 py-2.5 text-xs font-bold text-white transition hover:bg-[#0F9D7A]"
          >
            Upload a PDF →
          </Link>
        </motion.section>
      )}

      {/* Quick-Launch Glass Cards */}
      <section className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {quickActions.map((card, idx) => (
          <motion.div
            key={card.to}
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45, delay: idx * 0.06 }}
            whileHover={{ y: -4 }}
            className="flex flex-col justify-between rounded-[1.75rem] border border-[#0D1F1A]/12 bg-white/75 p-6 shadow-[0_18px_50px_rgba(13,31,26,0.05)] backdrop-blur-2xl transition-colors hover:border-[#0F9D7A]/40"
          >
            <div>
              <div className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
                {card.tag}
              </div>
              <h2 className="mt-2 text-xl font-bold tracking-tight text-[#0D1F1A]">
                {card.title}
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-[#0D1F1A]/65">{card.desc}</p>
            </div>

            <Link
              to={card.to}
              className="mt-6 inline-flex items-center justify-between rounded-full border border-[#0D1F1A]/12 bg-white px-4 py-2.5 text-xs font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:bg-[#0D1F1A] hover:text-white"
            >
              <span>{card.cta}</span>
              <span>→</span>
            </Link>
          </motion.div>
        ))}
      </section>
    </div>
  )
}
