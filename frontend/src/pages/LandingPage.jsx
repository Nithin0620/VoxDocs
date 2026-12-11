import React, { useEffect, useRef } from 'react'
import Lenis from 'lenis'
import { motion, useScroll, useSpring } from 'framer-motion'
import LandingNav from '../components/landing/LandingNav'
import HeroStage from '../components/landing/HeroStage'
import PipelineSection from '../components/landing/PipelineSection'
import CapabilitiesSection from '../components/landing/CapabilitiesSection'
import ArchitectureAndCta from '../components/landing/ArchitectureAndCta'

export default function LandingPage() {
  const lenisRef = useRef(null)
  const { scrollYProgress } = useScroll()
  const scaleX = useSpring(scrollYProgress, {
    stiffness: 120,
    damping: 24,
    restDelta: 0.001,
  })

  useEffect(() => {
    const lenis = new Lenis({
      lerp: 0.075,
      smoothWheel: true,
      wheelMultiplier: 0.9,
    })
    lenisRef.current = lenis

    let rafId = 0
    function raf(time) {
      lenis.raf(time)
      rafId = requestAnimationFrame(raf)
    }
    rafId = requestAnimationFrame(raf)

    return () => {
      cancelAnimationFrame(rafId)
      lenis.destroy()
      lenisRef.current = null
    }
  }, [])

  function scrollToSection(sectionId) {
    const target = document.getElementById(sectionId)
    if (!target) return
    if (lenisRef.current) {
      lenisRef.current.scrollTo(target, { offset: -64, duration: 1.3 })
    } else {
      target.scrollIntoView({ behavior: 'smooth' })
    }
  }

  return (
    <div className="min-h-screen bg-white text-[#0D1F1A] selection:bg-[#0F9D7A]/20 selection:text-[#0D1F1A]">
      {/* Top scroll progress hairline */}
      <motion.div
        style={{ scaleX }}
        className="fixed left-0 right-0 top-0 z-50 h-[3px] origin-left bg-[#0F9D7A]"
      />

      <LandingNav onNavigateSection={scrollToSection} />
      <main>
        <HeroStage onExplorePipeline={() => scrollToSection('pipeline')} />
        <PipelineSection />
        <CapabilitiesSection />
        <ArchitectureAndCta />
      </main>
    </div>
  )
}
