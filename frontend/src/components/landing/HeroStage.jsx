import React, { useRef } from 'react'
import { Link } from 'react-router-dom'
import { motion, useMotionValue, useScroll, useSpring, useTransform } from 'framer-motion'
import { useAuth } from '../../context/AuthContext'

const SOUND_BARS = [
  24, 52, 36, 78, 58, 92, 42, 98, 66, 46, 84, 54,
  94, 70, 38, 80, 50, 86, 62, 40, 74, 46, 60, 30,
]

export default function HeroStage({ onExplorePipeline }) {
  const { isAuthenticated } = useAuth()
  const heroRef = useRef(null)
  const { scrollYProgress } = useScroll({
    target: heroRef,
    offset: ['start start', 'end start'],
  })

  const stageY = useTransform(scrollYProgress, [0, 1], [0, 50])
  const badgeTopY = useTransform(scrollYProgress, [0, 1], [0, -45])
  const badgeBottomY = useTransform(scrollYProgress, [0, 1], [0, 35])

  // Interactive 3D perspective tilt
  const mouseX = useMotionValue(0)
  const mouseY = useMotionValue(0)
  const rotateX = useSpring(useTransform(mouseY, [-0.5, 0.5], [7, -7]), {
    stiffness: 180,
    damping: 22,
  })
  const rotateY = useSpring(useTransform(mouseX, [-0.5, 0.5], [-8, 8]), {
    stiffness: 180,
    damping: 22,
  })

  function handlePointerMove(e) {
    const rect = e.currentTarget.getBoundingClientRect()
    const x = (e.clientX - rect.left) / rect.width - 0.5
    const y = (e.clientY - rect.top) / rect.height - 0.5
    mouseX.set(x)
    mouseY.set(y)
  }

  function handlePointerLeave() {
    mouseX.set(0)
    mouseY.set(0)
  }

  return (
    <section
      ref={heroRef}
      className="relative overflow-hidden border-b border-[#0D1F1A]/10 bg-white pb-24 pt-32 sm:pb-32 sm:pt-36"
    >
      {/* Subtle glass-orb ambient refraction */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute right-[8%] top-20 h-[420px] w-[420px] rounded-full bg-[#0F9D7A]/[0.07] blur-[100px]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute left-[4%] bottom-10 h-[300px] w-[300px] rounded-full bg-[#0D1F1A]/[0.04] blur-[90px]"
      />

      <div className="relative mx-auto grid max-w-7xl items-center gap-14 px-5 sm:px-8 lg:grid-cols-12 lg:gap-12">
        {/* Left editorial copy */}
        <div className="lg:col-span-6">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            className="inline-flex items-center gap-2 rounded-full border border-[#0D1F1A]/12 bg-white/80 px-3.5 py-1.5 text-[11px] font-semibold uppercase tracking-[0.2em] text-[#0D1F1A]/80 shadow-sm backdrop-blur-md"
          >
            <span className="h-1.5 w-1.5 rounded-full bg-[#0F9D7A]" />
            Acoustic Document Intelligence
          </motion.div>

          <motion.h1
            initial={{ opacity: 0, y: 22 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.75, delay: 0.08, ease: [0.22, 1, 0.36, 1] }}
            className="mt-6 text-4xl font-bold leading-[1.04] tracking-tight text-[#0D1F1A] sm:text-6xl"
          >
            Speak to your{' '}
            <span className="relative inline-block text-[#0F9D7A]">
              documents.
              <motion.span
                initial={{ scaleX: 0 }}
                animate={{ scaleX: 1 }}
                transition={{ duration: 0.85, delay: 0.45, ease: [0.22, 1, 0.36, 1] }}
                className="absolute -bottom-1 left-0 h-[3px] w-full origin-left bg-[#0F9D7A]"
              />
            </span>{' '}
            Hear every answer.
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, delay: 0.16, ease: [0.22, 1, 0.36, 1] }}
            className="mt-6 max-w-xl text-base leading-relaxed text-[#0D1F1A]/70 sm:text-lg"
          >
            Upload PDFs, index them into isolated semantic vectors, ask naturally with
            Whisper voice input, and listen to cited answers synthesized by ElevenLabs.
          </motion.p>

          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, delay: 0.24, ease: [0.22, 1, 0.36, 1] }}
            className="mt-9 flex flex-wrap items-center gap-4"
          >
            <Link
              to={isAuthenticated ? '/dashboard' : '/signup'}
              className="rounded-full bg-[#0D1F1A] px-7 py-3.5 text-sm font-semibold text-white shadow-[0_14px_30px_rgba(13,31,26,0.18)] transition-all hover:-translate-y-0.5 hover:bg-[#0F9D7A]"
            >
              {isAuthenticated ? 'Open Workspace' : 'Launch Workspace'}
            </Link>
            <button
              type="button"
              onClick={onExplorePipeline}
              className="group inline-flex items-center gap-2 rounded-full border border-[#0D1F1A]/15 bg-white/75 px-6 py-3.5 text-sm font-semibold text-[#0D1F1A] backdrop-blur-md transition-all hover:border-[#0F9D7A] hover:text-[#0F9D7A]"
            >
              <span>Explore Pipeline</span>
              <span className="transition-transform group-hover:translate-y-0.5">↓</span>
            </button>
          </motion.div>

          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.8, delay: 0.35 }}
            className="mt-12 grid max-w-lg grid-cols-3 gap-6 border-t border-[#0D1F1A]/10 pt-6"
          >
            {[
              ['PDF -> Chunks', 'Token-aware overlap'],
              ['Qdrant + Groq', 'Per-user isolated RAG'],
              ['Whisper + ElevenLabs', 'Two-way voice loop'],
            ].map(([title, sub]) => (
              <div key={title}>
                <div className="text-sm font-bold text-[#0D1F1A]">{title}</div>
                <div className="mt-0.5 text-xs text-[#0D1F1A]/60">{sub}</div>
              </div>
            ))}
          </motion.div>
        </div>

        {/* Right 3D interactive glassmorphic sculpture stage */}
        <div
          className="relative lg:col-span-6"
          style={{ perspective: 1200 }}
          onPointerMove={handlePointerMove}
          onPointerLeave={handlePointerLeave}
        >
          <motion.div
            style={{ y: stageY, rotateX, rotateY, transformStyle: 'preserve-3d' }}
            className="relative mx-auto max-w-lg"
          >
            {/* Main 3D Glass Bezel with bespoke 3D sculpture */}
            <div className="relative overflow-hidden rounded-[2.25rem] border border-[#0D1F1A]/12 bg-white/60 p-3 shadow-[0_32px_90px_rgba(13,31,26,0.1)] backdrop-blur-2xl">
              <div className="relative overflow-hidden rounded-[1.75rem] bg-white">
                <motion.img
                  src="/images/hero-sculpture.jpg"
                  alt="VoxDocs 3D acoustic prism sculpture"
                  animate={{ scale: [1, 1.03, 1] }}
                  transition={{ duration: 10, repeat: Infinity, ease: 'easeInOut' }}
                  className="h-[370px] w-full object-cover sm:h-[430px]"
                />
                <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-white/75 via-transparent to-white/10" />
              </div>
            </div>

            {/* Floating Top-Left Glass HUD (sibling of overflow-hidden so translateZ stays 3D) */}
            <motion.div
              style={{ y: badgeTopY, transform: 'translateZ(42px)' }}
              className="absolute left-6 top-6 rounded-2xl border border-white/80 bg-white/75 px-4 py-3 shadow-[0_16px_40px_rgba(13,31,26,0.08)] backdrop-blur-xl"
            >
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-[#0F9D7A]" />
                <span className="text-[11px] font-bold uppercase tracking-wider text-[#0D1F1A]">
                  Qdrant Vector Sync
                </span>
              </div>
              <div className="mt-1 text-xs font-medium text-[#0D1F1A]/70">
                42 chunks · 0.96 cosine match
              </div>
            </motion.div>

            {/* Floating Bottom Glass Voice Player (sibling of overflow-hidden so translateZ stays 3D) */}
            <motion.div
              style={{ y: badgeBottomY, transform: 'translateZ(58px)' }}
              className="absolute bottom-6 left-6 right-6 rounded-2xl border border-white/90 bg-white/80 p-4 shadow-[0_20px_50px_rgba(13,31,26,0.12)] backdrop-blur-2xl"
            >
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold uppercase tracking-wider text-[#0D1F1A]">
                  ElevenLabs Voice Stream
                </span>
                <span className="rounded-full bg-[#0F9D7A]/12 px-2.5 py-0.5 text-[10px] font-bold text-[#0F9D7A]">
                  p. 14 cited
                </span>
              </div>

              <div className="mt-3 flex h-9 items-end justify-between gap-1">
                {SOUND_BARS.map((height, idx) => (
                  <motion.span
                    key={idx}
                    animate={{
                      height: [
                        `${Math.max(20, height * 0.4)}%`,
                        `${height}%`,
                        `${Math.max(22, height * 0.45)}%`,
                      ],
                    }}
                    transition={{
                      duration: 1.05 + (idx % 5) * 0.16,
                      repeat: Infinity,
                      ease: 'easeInOut',
                      delay: idx * 0.035,
                    }}
                    className={`w-full rounded-full ${
                      idx % 3 === 0 ? 'bg-[#0F9D7A]' : 'bg-[#0D1F1A]/80'
                    }`}
                  />
                ))}
              </div>
            </motion.div>
          </motion.div>
        </div>
      </div>
    </section>
  )
}
