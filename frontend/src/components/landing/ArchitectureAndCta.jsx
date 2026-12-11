import React from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useAuth } from '../../context/AuthContext'

const STACK_ITEMS = [
  'FastAPI',
  'MongoDB Atlas',
  'Qdrant Vector DB',
  'Groq gpt-oss-120b',
  'OpenAI Embeddings',
  'OpenAI Whisper STT',
  'ElevenLabs TTS',
  'React 18 + Vite',
  'Docker Compose',
]

export default function ArchitectureAndCta() {
  const { isAuthenticated } = useAuth()

  return (
    <>
      {/* Continuous Tech Stack Marquee */}
      <section id="architecture" className="overflow-hidden border-b border-[#0D1F1A]/10 bg-white py-14">
        <div className="mx-auto mb-6 max-w-7xl px-5 text-center sm:px-8">
          <span className="text-xs font-bold uppercase tracking-[0.22em] text-[#0D1F1A]/55">
            Powered By Production-Grade Stack
          </span>
        </div>

        <div className="relative flex overflow-hidden">
          <motion.div
            animate={{ x: ['0%', '-50%'] }}
            transition={{ duration: 28, repeat: Infinity, ease: 'linear' }}
            className="flex shrink-0 items-center gap-4 pr-4"
          >
            {[...STACK_ITEMS, ...STACK_ITEMS].map((item, idx) => (
              <span
                key={`${item}-${idx}`}
                className={`whitespace-nowrap rounded-full border px-5 py-2 text-sm font-semibold backdrop-blur-md ${
                  idx % 3 === 0
                    ? 'border-[#0F9D7A]/35 bg-[#0F9D7A]/5 text-[#0F9D7A]'
                    : 'border-[#0D1F1A]/12 bg-white/80 text-[#0D1F1A]'
                }`}
              >
                {item}
              </span>
            ))}
          </motion.div>
        </div>
      </section>

      {/* Branded Image-Backed Glassmorphic Footer + Closing CTA */}
      <footer className="bg-white px-4 pb-10 pt-16 sm:px-8 sm:pt-24">
        <div className="relative mx-auto max-w-7xl overflow-hidden rounded-[2.5rem] border border-[#0D1F1A]/15 bg-[#0D1F1A] text-white shadow-[0_36px_90px_rgba(13,31,26,0.18)]">
          {/* Background architectural glass-wave image */}
          <img
            src="/images/footer-bg.jpg"
            alt=""
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-80"
          />
          {/* Deep forest gradient & frosted glass veil */}
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 bg-gradient-to-br from-[#0D1F1A]/85 via-[#0D1F1A]/65 to-[#0D1F1A]/90 backdrop-blur-[2px]"
          />

          <div className="relative z-10 p-8 sm:p-14">
            {/* Top CTA Glass Banner */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
              className="flex flex-col justify-between gap-8 rounded-[2rem] border border-white/15 bg-white/[0.06] p-7 backdrop-blur-2xl lg:flex-row lg:items-center lg:p-10"
            >
              <div className="max-w-xl">
                <span className="inline-flex items-center gap-2 rounded-full border border-[#0F9D7A]/40 bg-[#0F9D7A]/15 px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.2em] text-[#0F9D7A]">
                  Ready in Seconds
                </span>
                <h2 className="mt-4 text-3xl font-bold tracking-tight text-white sm:text-4xl">
                  Turn static PDFs into a living voice conversation.
                </h2>
                <p className="mt-3 text-sm leading-relaxed text-white/75 sm:text-base">
                  Upload your first document, open a voice or text session, and hear
                  cited answers synthesized immediately.
                </p>
              </div>

              <div className="flex shrink-0 flex-wrap items-center gap-3">
                <Link
                  to={isAuthenticated ? '/dashboard' : '/signup'}
                  className="rounded-full bg-[#0F9D7A] px-7 py-3.5 text-sm font-semibold text-white shadow-[0_14px_30px_rgba(15,157,122,0.3)] transition-all hover:-translate-y-0.5 hover:bg-white hover:text-[#0D1F1A]"
                >
                  {isAuthenticated ? 'Open Workspace' : 'Create Free Account'}
                </Link>
                {!isAuthenticated && (
                  <Link
                    to="/login"
                    className="rounded-full border border-white/25 bg-white/5 px-6 py-3.5 text-sm font-semibold text-white backdrop-blur-md transition-colors hover:border-[#0F9D7A] hover:text-[#0F9D7A]"
                  >
                    Sign In
                  </Link>
                )}
              </div>
            </motion.div>

            {/* Brand & Sitemap Grid */}
            <div className="mt-14 grid gap-10 border-t border-white/15 pt-12 md:grid-cols-12">
              <div className="md:col-span-5">
                <Link to="/" className="inline-flex items-center gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-2xl border border-white/20 bg-white/10 backdrop-blur-xl">
                    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
                      <rect x="4" y="8" width="2.4" height="8" rx="1.2" fill="#FFFFFF" />
                      <rect x="8.8" y="4" width="2.4" height="16" rx="1.2" fill="#0F9D7A" />
                      <rect x="13.6" y="6.5" width="2.4" height="11" rx="1.2" fill="#FFFFFF" />
                      <rect x="18.4" y="9.5" width="2.4" height="5" rx="1.2" fill="#0F9D7A" />
                    </svg>
                  </span>
                  <span className="text-xl font-bold tracking-tight text-white">
                    Vox<span className="text-[#0F9D7A]">Docs</span>
                  </span>
                </Link>
                <p className="mt-4 max-w-sm text-sm leading-relaxed text-white/65">
                  Acoustic Document Intelligence. Combining token-aware RAG, Groq
                  inference, OpenAI Whisper, and ElevenLabs voice synthesis in one
                  per-user isolated workspace.
                </p>
              </div>

              <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 md:col-span-7">
                <div>
                  <div className="text-xs font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
                    Workspace
                  </div>
                  <ul className="mt-4 space-y-2.5 text-sm text-white/75">
                    <li><Link to="/upload" className="transition-colors hover:text-white">Upload PDF</Link></li>
                    <li><Link to="/documents" className="transition-colors hover:text-white">Document Library</Link></li>
                    <li><Link to="/ask" className="transition-colors hover:text-white">RAG Q&amp;A</Link></li>
                    <li><Link to="/voice" className="transition-colors hover:text-white">Voice Studio</Link></li>
                  </ul>
                </div>

                <div>
                  <div className="text-xs font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
                    Platform
                  </div>
                  <ul className="mt-4 space-y-2.5 text-sm text-white/75">
                    <li><Link to="/sessions" className="transition-colors hover:text-white">Chat Sessions</Link></li>
                    <li><Link to="/dashboard" className="transition-colors hover:text-white">API Health</Link></li>
                    <li><Link to="/login" className="transition-colors hover:text-white">Sign In</Link></li>
                    <li><Link to="/signup" className="transition-colors hover:text-white">Create Account</Link></li>
                  </ul>
                </div>

                <div className="col-span-2 sm:col-span-1">
                  <div className="text-xs font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
                    Architecture
                  </div>
                  <ul className="mt-4 space-y-2.5 text-sm text-white/75">
                    <li>FastAPI + Motor</li>
                    <li>Qdrant / FAISS</li>
                    <li>Whisper + ElevenLabs</li>
                    <li>JWT + Google OAuth</li>
                  </ul>
                </div>
              </div>
            </div>

            {/* Bottom copyright bar */}
            <div className="mt-12 flex flex-col items-center justify-between gap-4 border-t border-white/15 pt-6 text-xs text-white/55 sm:flex-row">
              <div>© {new Date().getFullYear()} VoxDocs. AI-Powered Voice Document Assistant.</div>
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-[#0F9D7A]" />
                <span>Strict 2-Color Acoustic Edition · MIT License</span>
              </div>
            </div>
          </div>
        </div>
      </footer>
    </>
  )
}
