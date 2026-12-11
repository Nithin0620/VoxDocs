import React from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useAuth } from '../context/AuthContext'

export const WORKSPACE_LINKS = [
  { path: '/dashboard', label: 'Overview', tag: 'HUD' },
  { path: '/upload', label: 'Upload PDF', tag: 'Ingest' },
  { path: '/documents', label: 'Documents', tag: 'Index' },
  { path: '/ask', label: 'RAG Q&A', tag: 'Groq' },
  { path: '/voice', label: 'Voice Studio', tag: 'Audio' },
  { path: '/sessions', label: 'Sessions', tag: 'Memory' },
]

function BrandLogo() {
  return (
    <Link to="/" className="group flex items-center gap-2.5">
      <span className="relative flex h-9 w-9 items-center justify-center rounded-xl border border-[#0D1F1A]/15 bg-white shadow-sm transition-transform duration-300 group-hover:scale-105">
        <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" aria-hidden="true">
          <rect x="4" y="8" width="2.4" height="8" rx="1.2" fill="#0D1F1A" />
          <rect x="8.8" y="4" width="2.4" height="16" rx="1.2" fill="#0F9D7A" />
          <rect x="13.6" y="6.5" width="2.4" height="11" rx="1.2" fill="#0D1F1A" />
          <rect x="18.4" y="9.5" width="2.4" height="5" rx="1.2" fill="#0F9D7A" />
        </svg>
      </span>
      <span className="text-lg font-bold tracking-tight text-[#0D1F1A]">
        Vox<span className="text-[#0F9D7A]">Docs</span>
      </span>
    </Link>
  )
}

export default function Sidebar() {
  const { user } = useAuth()
  const location = useLocation()

  return (
    <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-[#0D1F1A]/10 bg-white/75 backdrop-blur-2xl md:flex md:flex-col">
      <div className="flex-1 overflow-y-auto p-5">
        <div className="flex items-center justify-between">
          <BrandLogo />
          <span className="rounded-full border border-[#0F9D7A]/30 bg-[#0F9D7A]/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#0F9D7A]">
            Live
          </span>
        </div>

        {/* Acoustic Workspace Status Card */}
        <div className="mt-5 rounded-[1.5rem] border border-[#0D1F1A]/12 bg-[#0D1F1A] p-4 text-white shadow-[0_18px_40px_rgba(13,31,26,0.14)]">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold uppercase tracking-[0.22em] text-[#0F9D7A]">
              Acoustic RAG
            </span>
            <span className="h-2 w-2 rounded-full bg-[#0F9D7A]" />
          </div>
          <div className="mt-2 text-sm font-bold tracking-tight">
            Private Vector Workspace
          </div>
          <div className="mt-1 text-xs leading-relaxed text-white/65">
            Per-user isolated PDFs, Groq synthesis &amp; ElevenLabs audio.
          </div>
        </div>

        {/* Navigation Links */}
        <nav className="mt-6 space-y-1.5">
          {WORKSPACE_LINKS.map(item => {
            const isActive = location.pathname === item.path
            return (
              <NavLink
                key={item.path}
                to={item.path}
                className={`relative flex items-center justify-between rounded-2xl px-4 py-3 text-sm font-semibold transition-colors ${
                  isActive ? 'text-white' : 'text-[#0D1F1A]/70 hover:bg-[#0D1F1A]/[0.04] hover:text-[#0D1F1A]'
                }`}
              >
                {isActive && (
                  <motion.span
                    layoutId="sidebar-active-pill"
                    transition={{ type: 'spring', stiffness: 380, damping: 32 }}
                    className="absolute inset-0 -z-10 rounded-2xl bg-[#0D1F1A] shadow-[0_10px_25px_rgba(13,31,26,0.18)]"
                  />
                )}
                <span>{item.label}</span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                    isActive
                      ? 'bg-[#0F9D7A]/25 text-[#0F9D7A]'
                      : 'bg-[#0D1F1A]/[0.05] text-[#0D1F1A]/45'
                  }`}
                >
                  {item.tag}
                </span>
              </NavLink>
            )
          })}
        </nav>
      </div>

      {user ? (
        <div className="border-t border-[#0D1F1A]/10 p-4">
          <div className="rounded-2xl border border-[#0D1F1A]/10 bg-white/80 p-3.5 shadow-sm backdrop-blur-xl">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#0D1F1A] text-xs font-bold text-white">
                {user.name?.slice(0, 1)?.toUpperCase() || 'U'}
              </div>
              <div className="min-w-0">
                <div className="truncate text-sm font-bold text-[#0D1F1A]">{user.name}</div>
                <div className="truncate text-xs text-[#0D1F1A]/55">{user.email}</div>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </aside>
  )
}
