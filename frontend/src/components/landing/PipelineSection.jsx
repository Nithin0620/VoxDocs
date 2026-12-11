import React, { useRef } from 'react'
import { motion, useScroll, useTransform } from 'framer-motion'

function StageVisual({ stageId }) {
  if (stageId === 'upload') {
    return (
      <div className="relative flex h-44 items-center justify-center overflow-hidden rounded-2xl border border-[#0D1F1A]/10 bg-[#0D1F1A]/[0.02] p-5">
        <div className="flex items-center gap-4">
          <motion.div
            animate={{ y: [0, -5, 0] }}
            transition={{ duration: 3.5, repeat: Infinity, ease: 'easeInOut' }}
            className="w-24 rounded-xl border border-[#0D1F1A]/20 bg-white p-3 shadow-sm"
          >
            <div className="text-[10px] font-bold text-[#0D1F1A]">report.pdf</div>
            <div className="mt-2 space-y-1.5">
              <div className="h-1.5 w-full rounded bg-[#0D1F1A]/20" />
              <div className="h-1.5 w-4/5 rounded bg-[#0D1F1A]/15" />
              <div className="h-1.5 w-full rounded bg-[#0F9D7A]/45" />
            </div>
          </motion.div>

          <motion.div
            animate={{ x: [0, 6, 0], opacity: [0.4, 1, 0.4] }}
            transition={{ duration: 1.8, repeat: Infinity }}
            className="text-sm font-bold text-[#0F9D7A]"
          >
            →
          </motion.div>

          <div className="space-y-2">
            {['Chunk 01 · 512t', 'Chunk 02 · overlap', 'Chunk 03 · 512t'].map((label, i) => (
              <motion.div
                key={label}
                initial={{ opacity: 0.5, x: -6 }}
                animate={{ opacity: [0.55, 1, 0.55], x: [0, 4, 0] }}
                transition={{ duration: 2.4, repeat: Infinity, delay: i * 0.35 }}
                className="rounded-lg border border-[#0F9D7A]/30 bg-white px-3 py-1.5 text-[11px] font-semibold text-[#0D1F1A]"
              >
                {label}
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  if (stageId === 'vectors') {
    const nodes = [
      { cx: 40, cy: 36, accent: false },
      { cx: 110, cy: 26, accent: true },
      { cx: 175, cy: 48, accent: false },
      { cx: 80, cy: 86, accent: true },
      { cx: 145, cy: 96, accent: false },
      { cx: 220, cy: 76, accent: true },
    ]
    return (
      <div className="relative flex h-44 items-center justify-center overflow-hidden rounded-2xl border border-[#0D1F1A]/10 bg-[#0D1F1A]/[0.02] p-4">
        <svg viewBox="0 0 260 120" className="h-full w-full max-w-[280px]" fill="none">
          <line x1="40" y1="36" x2="110" y2="26" stroke="#0D1F1A" strokeOpacity="0.18" strokeWidth="1.5" />
          <line x1="110" y1="26" x2="175" y2="48" stroke="#0F9D7A" strokeOpacity="0.55" strokeWidth="1.5" />
          <line x1="110" y1="26" x2="80" y2="86" stroke="#0F9D7A" strokeOpacity="0.45" strokeWidth="1.5" />
          <line x1="80" y1="86" x2="145" y2="96" stroke="#0D1F1A" strokeOpacity="0.18" strokeWidth="1.5" />
          <line x1="175" y1="48" x2="220" y2="76" stroke="#0F9D7A" strokeOpacity="0.55" strokeWidth="1.5" />
          {nodes.map((n, idx) => (
            <motion.circle
              key={idx}
              cx={n.cx}
              cy={n.cy}
              r={n.accent ? 7 : 5}
              fill={n.accent ? '#0F9D7A' : '#0D1F1A'}
              animate={{ cy: [n.cy, n.cy - 5, n.cy] }}
              transition={{ duration: 2.6 + idx * 0.2, repeat: Infinity, ease: 'easeInOut' }}
            />
          ))}
        </svg>
        <span className="absolute bottom-3 right-3 rounded-full border border-[#0D1F1A]/15 bg-white px-2.5 py-0.5 text-[10px] font-semibold text-[#0D1F1A]">
          Qdrant · user_id filter
        </span>
      </div>
    )
  }

  if (stageId === 'rag') {
    return (
      <div className="relative flex h-44 flex-col justify-between overflow-hidden rounded-2xl border border-[#0D1F1A]/10 bg-[#0D1F1A]/[0.02] p-5">
        <div className="flex items-center justify-between text-[11px] font-semibold">
          <span className="text-[#0D1F1A]/70">Groq · gpt-oss-120b</span>
          <span className="rounded-full bg-[#0F9D7A]/15 px-2.5 py-0.5 text-[#0F9D7A]">
            Confidence 96%
          </span>
        </div>
        <div className="space-y-2 rounded-xl border border-[#0D1F1A]/10 bg-white p-3.5">
          <motion.div
            animate={{ width: ['40%', '96%', '96%'] }}
            transition={{ duration: 2.8, repeat: Infinity, ease: 'easeInOut' }}
            className="h-2 rounded-full bg-[#0D1F1A]/80"
          />
          <motion.div
            animate={{ width: ['25%', '82%', '82%'] }}
            transition={{ duration: 2.8, delay: 0.2, repeat: Infinity, ease: 'easeInOut' }}
            className="h-2 rounded-full bg-[#0F9D7A]"
          />
        </div>
        <div className="flex gap-2">
          {['Source p.4', 'Source p.11'].map((src) => (
            <span
              key={src}
              className="rounded-md border border-[#0D1F1A]/15 bg-white px-2 py-0.5 text-[10px] font-semibold text-[#0D1F1A]/75"
            >
              {src}
            </span>
          ))}
        </div>
      </div>
    )
  }

  if (stageId === 'stt') {
    return (
      <div className="relative flex h-44 items-center justify-between gap-4 overflow-hidden rounded-2xl border border-[#0D1F1A]/10 bg-[#0D1F1A]/[0.02] px-6">
        <div className="relative flex h-16 w-16 shrink-0 items-center justify-center rounded-full border border-[#0F9D7A]/40 bg-white">
          <motion.span
            animate={{ scale: [1, 1.45, 1], opacity: [0.55, 0, 0.55] }}
            transition={{ duration: 2, repeat: Infinity }}
            className="absolute inset-0 rounded-full border border-[#0F9D7A]"
          />
          <svg viewBox="0 0 24 24" className="h-6 w-6 text-[#0D1F1A]" fill="none" stroke="currentColor" strokeWidth="2">
            <rect x="9" y="3" width="6" height="11" rx="3" />
            <path d="M5 11a7 7 0 0 0 14 0" />
            <line x1="12" y1="18" x2="12" y2="21" />
          </svg>
        </div>

        <div className="flex-1 rounded-xl border border-[#0D1F1A]/15 bg-white p-3.5">
          <div className="text-[10px] font-bold uppercase tracking-wider text-[#0F9D7A]">
            OpenAI Whisper STT
          </div>
          <motion.div
            animate={{ opacity: [0.5, 1, 0.5] }}
            transition={{ duration: 2.2, repeat: Infinity }}
            className="mt-1.5 text-xs font-medium text-[#0D1F1A]"
          >
            “Summarize the termination clause in section four.”
          </motion.div>
        </div>
      </div>
    )
  }

  // tts
  return (
    <div className="relative flex h-44 items-center justify-center overflow-hidden rounded-2xl border border-[#0D1F1A]/10 bg-[#0D1F1A]/[0.02] p-5">
      <div className="relative flex items-center justify-center">
        {[1, 2, 3].map((ring) => (
          <motion.span
            key={ring}
            animate={{ scale: [0.85, 1.5 + ring * 0.25], opacity: [0.5, 0] }}
            transition={{ duration: 2.4, repeat: Infinity, delay: ring * 0.5, ease: 'easeOut' }}
            className="absolute h-16 w-16 rounded-full border border-[#0F9D7A]"
          />
        ))}
        <div className="relative z-10 flex h-14 w-14 items-center justify-center rounded-full bg-[#0D1F1A] text-white">
          <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
            <path d="M15.5 8.5a5 5 0 0 1 0 7" stroke="#0F9D7A" />
          </svg>
        </div>
      </div>
      <span className="absolute bottom-3 left-4 text-[11px] font-semibold text-[#0D1F1A]/75">
        ElevenLabs Multilingual v2 · MP3 stream
      </span>
    </div>
  )
}

const STAGES = [
  {
    id: 'upload',
    step: '01',
    title: 'PDF Upload & Token-Aware Chunking',
    description:
      'Drop in any PDF. VoxDocs extracts clean text, splits it into overlapping token windows, and tracks idempotent document hashes so nothing duplicates.',
    badge: 'Ingestion',
  },
  {
    id: 'vectors',
    step: '02',
    title: 'Semantic Embeddings & Vector Indexing',
    description:
      'Every chunk is embedded with OpenAI text-embedding-3-small and stored in Qdrant (or local FAISS fallback) with strict per-user payload filtering.',
    badge: 'Indexing',
  },
  {
    id: 'rag',
    step: '03',
    title: 'Grounded RAG Q&A with Groq LLM',
    description:
      'Queries retrieve the highest-similarity chunks within a hard context budget and synthesize grounded answers with source citations and confidence scores.',
    badge: 'Synthesis',
  },
  {
    id: 'stt',
    step: '04',
    title: 'Whisper Speech-to-Text Input',
    description:
      'Speak naturally into your microphone. OpenAI Whisper transcribes your audio into crisp queries ready for instant retrieval.',
    badge: 'Voice In',
  },
  {
    id: 'tts',
    step: '05',
    title: 'ElevenLabs Spoken Answers',
    description:
      'Hear every response read back in natural studio-grade audio via ElevenLabs, turning dense documents into hands-free briefings.',
    badge: 'Voice Out',
  },
]

export default function PipelineSection() {
  const containerRef = useRef(null)
  const { scrollYProgress } = useScroll({
    target: containerRef,
    offset: ['start 75%', 'end 75%'],
  })

  const spineHeight = useTransform(scrollYProgress, [0, 1], ['0%', '100%'])

  return (
    <section id="pipeline" ref={containerRef} className="relative overflow-hidden border-b border-[#0D1F1A]/10 bg-white py-24 sm:py-32">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute left-1/2 top-1/3 h-[520px] w-[520px] -translate-x-1/2 rounded-full bg-[#0F9D7A]/[0.05] blur-[120px]"
      />
      <div className="relative mx-auto max-w-7xl px-5 sm:px-8">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.3 }}
          transition={{ duration: 0.65 }}
          className="max-w-2xl"
        >
          <span className="text-xs font-bold uppercase tracking-[0.22em] text-[#0F9D7A]">
            End-to-End Pipeline
          </span>
          <h2 className="mt-3 text-3xl font-bold tracking-tight text-[#0D1F1A] sm:text-5xl">
            From raw PDF to spoken insight in five steps.
          </h2>
          <p className="mt-4 text-base leading-relaxed text-[#0D1F1A]/70">
            Every stage is asynchronous, isolated per user, and built for low-latency
            voice and text interactions.
          </p>
        </motion.div>

        <div className="relative mt-16">
          {/* Animated scroll spine */}
          <div
            aria-hidden="true"
            className="absolute bottom-0 left-5 top-0 hidden w-[2px] bg-[#0D1F1A]/10 md:block"
          >
            <motion.div
              style={{ height: spineHeight }}
              className="w-full origin-top bg-[#0F9D7A]"
            />
          </div>

          <div className="space-y-10 md:space-y-14">
            {STAGES.map((stage, idx) => (
              <motion.div
                key={stage.id}
                initial={{ opacity: 0, y: 28 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.25 }}
                transition={{ duration: 0.65, delay: idx * 0.05, ease: [0.22, 1, 0.36, 1] }}
                className="relative grid items-center gap-8 rounded-[2rem] border border-[#0D1F1A]/12 bg-white/70 p-6 shadow-[0_20px_60px_rgba(13,31,26,0.05)] backdrop-blur-2xl transition-all hover:border-[#0F9D7A]/40 hover:shadow-[0_28px_70px_rgba(13,31,26,0.08)] sm:p-8 md:ml-14 lg:grid-cols-12"
              >
                {/* Node dot on spine */}
                <span
                  aria-hidden="true"
                  className="absolute -left-[45px] top-1/2 hidden h-5 w-5 -translate-y-1/2 items-center justify-center rounded-full border-2 border-[#0F9D7A] bg-white md:flex"
                >
                  <span className="h-2 w-2 rounded-full bg-[#0F9D7A]" />
                </span>

                <div className="lg:col-span-6">
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-bold tracking-widest text-[#0F9D7A]">
                      {stage.step}
                    </span>
                    <span className="rounded-full border border-[#0D1F1A]/15 px-3 py-0.5 text-[11px] font-semibold text-[#0D1F1A]/75">
                      {stage.badge}
                    </span>
                  </div>
                  <h3 className="mt-3 text-2xl font-bold tracking-tight text-[#0D1F1A]">
                    {stage.title}
                  </h3>
                  <p className="mt-3 text-sm leading-relaxed text-[#0D1F1A]/70 sm:text-base">
                    {stage.description}
                  </p>
                </div>

                <div className="lg:col-span-6">
                  <StageVisual stageId={stage.id} />
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}
