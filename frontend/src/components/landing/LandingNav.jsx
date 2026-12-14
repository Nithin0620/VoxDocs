import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useAuth } from '../../context/AuthContext'
import ThemeToggle from '../ThemeToggle'

export default function LandingNav({ onNavigateSection }) {
  const { isAuthenticated } = useAuth()
  const [hovered, setHovered] = useState(null)

  const navItems = [
    { id: 'pipeline', label: 'Pipeline' },
    { id: 'capabilities', label: 'Capabilities' },
    { id: 'architecture', label: 'Architecture' },
  ]

  return (
    <motion.header
      initial={{ y: -24, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
      className="fixed left-0 right-0 top-4 z-40 px-4 sm:px-8"
    >
      <div className="mx-auto flex max-w-6xl items-center justify-between rounded-full border border-[#0D1F1A]/10 bg-white/70 px-4 py-2.5 shadow-[0_12px_40px_rgba(13,31,26,0.06)] backdrop-blur-2xl sm:px-6">
        <Link to="/" className="group flex items-center gap-2.5">
          <span className="relative flex h-8 w-8 items-center justify-center rounded-full border border-[#0D1F1A]/15 bg-white/90 shadow-sm transition-transform duration-300 group-hover:scale-105">
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" aria-hidden="true">
              <rect x="4" y="8" width="2.4" height="8" rx="1.2" fill="#0D1F1A" />
              <rect x="8.8" y="4" width="2.4" height="16" rx="1.2" fill="#0F9D7A" />
              <rect x="13.6" y="6.5" width="2.4" height="11" rx="1.2" fill="#0D1F1A" />
              <rect x="18.4" y="9.5" width="2.4" height="5" rx="1.2" fill="#0F9D7A" />
            </svg>
          </span>
          <span className="text-base font-bold tracking-tight text-[#0D1F1A]">
            Vox<span className="text-[#0F9D7A]">Docs</span>
          </span>
        </Link>

        <nav
          onMouseLeave={() => setHovered(null)}
          className="relative hidden items-center gap-1 rounded-full border border-[#0D1F1A]/8 bg-[#0D1F1A]/[0.03] p-1 md:flex"
        >
          {navItems.map((item) => (
            <button
              key={item.id}
              type="button"
              onMouseEnter={() => setHovered(item.id)}
              onClick={() => onNavigateSection(item.id)}
              className="relative z-10 rounded-full px-4 py-1.5 text-xs font-semibold tracking-wide text-[#0D1F1A]/75 transition-colors hover:text-[#0D1F1A]"
            >
              {hovered === item.id && (
                <motion.span
                  layoutId="landing-nav-pill"
                  transition={{ type: 'spring', stiffness: 380, damping: 32 }}
                  className="absolute inset-0 -z-10 rounded-full bg-white shadow-sm"
                />
              )}
              {item.label}
            </button>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <ThemeToggle />
          {isAuthenticated ? (
            <Link
              to="/dashboard"
              className="rounded-full bg-[#0D1F1A] px-5 py-2 text-xs font-semibold tracking-wide text-white shadow-sm transition-all hover:bg-[#0F9D7A]"
            >
              Open Dashboard
            </Link>
          ) : (
            <>
              <Link
                to="/login"
                className="rounded-full px-4 py-2 text-xs font-semibold text-[#0D1F1A]/80 transition-colors hover:text-[#0F9D7A]"
              >
                Sign In
              </Link>
              <Link
                to="/signup"
                className="rounded-full bg-[#0D1F1A] px-5 py-2 text-xs font-semibold tracking-wide text-white shadow-sm transition-all hover:bg-[#0F9D7A]"
              >
                Get Started
              </Link>
            </>
          )}
        </div>
      </div>
    </motion.header>
  )
}
