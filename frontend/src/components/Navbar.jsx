import React from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { WORKSPACE_LINKS } from './Sidebar'

const ROUTE_TITLES = {
  '/dashboard': { title: 'Workspace Overview', subtitle: 'System telemetry & quick launch' },
  '/upload': { title: 'Upload & Chunking', subtitle: 'Ingest PDFs into semantic vectors' },
  '/documents': { title: 'Document Library', subtitle: 'Inspect indexed chunks & embeddings' },
  '/ask': { title: 'RAG Q&A Studio', subtitle: 'Grounded answers with source citations' },
  '/voice': { title: 'Voice Studio', subtitle: 'Whisper STT & ElevenLabs TTS' },
  '/sessions': { title: 'Chat Sessions', subtitle: 'Persistent conversation memory' },
}

export default function Navbar() {
  const { user, signOut } = useAuth()
  const location = useLocation()
  const meta = ROUTE_TITLES[location.pathname] || {
    title: 'VoxDocs Workspace',
    subtitle: 'Acoustic Document Intelligence',
  }

  return (
    <header className="sticky top-0 z-20 border-b border-[#0D1F1A]/10 bg-white/75 backdrop-blur-2xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          {/* Mobile brand mark */}
          <Link to="/" className="flex items-center gap-2 md:hidden">
            <span className="flex h-8 w-8 items-center justify-center rounded-xl border border-[#0D1F1A]/15 bg-white shadow-sm">
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" aria-hidden="true">
                <rect x="4" y="8" width="2.4" height="8" rx="1.2" fill="#0D1F1A" />
                <rect x="8.8" y="4" width="2.4" height="16" rx="1.2" fill="#0F9D7A" />
                <rect x="13.6" y="6.5" width="2.4" height="11" rx="1.2" fill="#0D1F1A" />
                <rect x="18.4" y="9.5" width="2.4" height="5" rx="1.2" fill="#0F9D7A" />
              </svg>
            </span>
          </Link>
          <div>
            <div className="text-base font-bold tracking-tight text-[#0D1F1A]">{meta.title}</div>
            <div className="text-xs text-[#0D1F1A]/55">{meta.subtitle}</div>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <Link
            to="/"
            className="hidden rounded-full border border-[#0D1F1A]/12 bg-white/80 px-3.5 py-2 text-xs font-semibold text-[#0D1F1A]/75 transition-colors hover:border-[#0F9D7A] hover:text-[#0F9D7A] sm:inline-flex"
          >
            Landing
          </Link>

          {user ? (
            <div className="hidden items-center gap-2.5 rounded-full border border-[#0D1F1A]/12 bg-white/80 px-3 py-1.5 shadow-sm lg:flex">
              <div className="flex h-7 w-7 items-center justify-center rounded-full bg-[#0F9D7A] text-xs font-bold text-white">
                {user.name?.slice(0, 1)?.toUpperCase() || 'U'}
              </div>
              <div className="leading-tight">
                <div className="text-xs font-bold text-[#0D1F1A]">{user.name}</div>
                <div className="text-[10px] uppercase tracking-wider text-[#0D1F1A]/50">
                  {user.provider || 'local'}
                </div>
              </div>
            </div>
          ) : null}

          <button
            type="button"
            onClick={signOut}
            className="rounded-full bg-[#0D1F1A] px-4 py-2 text-xs font-semibold text-white shadow-sm transition-all hover:bg-[#0F9D7A]"
          >
            Sign Out
          </button>
        </div>
      </div>

      {/* Mobile horizontal navigation pills */}
      <nav className="flex gap-1.5 overflow-x-auto border-t border-[#0D1F1A]/8 px-4 py-2 md:hidden">
        {WORKSPACE_LINKS.map(item => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `shrink-0 rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                isActive
                  ? 'bg-[#0D1F1A] text-white'
                  : 'border border-[#0D1F1A]/10 bg-white/80 text-[#0D1F1A]/70'
              }`
            }
          >
            {item.label}
          </NavLink>
        ))}
      </nav>
    </header>
  )
}
