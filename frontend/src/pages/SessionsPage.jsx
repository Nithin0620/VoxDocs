import React, { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { getAllSessions, getSessionHistory, createSession, deleteSession } from '../api'
import Loading from '../components/Loading'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'
import SessionCard from '../components/SessionCard'

export default function SessionsPage() {
  const [sessions, setSessions] = useState([])
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)
  const [detailLoading, setDetailLoading] = useState(false)
  const [error, setError] = useState(null)
  const [creating, setCreating] = useState(false)

  useEffect(() => {
    loadSessions()
  }, [])

  async function loadSessions() {
    setLoading(true)
    setError(null)
    try {
      const data = await getAllSessions()
      setSessions(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function openSession(id) {
    setDetailLoading(true)
    setError(null)
    try {
      const data = await getSessionHistory(id)
      setSelected(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setDetailLoading(false)
    }
  }

  async function handleCreate() {
    setCreating(true)
    setError(null)
    try {
      await createSession(null)
      await loadSessions()
    } catch (err) {
      setError(err.message)
    } finally {
      setCreating(false)
    }
  }

  async function handleDelete(id) {
    if (!window.confirm('Delete this session?')) return
    try {
      await deleteSession(id)
      await loadSessions()
      if (selected?.session?.id === id) setSelected(null)
    } catch (err) {
      setError(err.message)
    }
  }

  if (loading) return <Loading message="Loading chat sessions..." />
  if (error) return <ErrorMessage error={error} />

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Left session list */}
      <div className="space-y-4 lg:col-span-4">
        <div className="glass-panel flex items-center justify-between p-4">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
              Threads
            </span>
            <h2 className="text-lg font-bold text-[#0D1F1A]">
              Sessions ({sessions.length})
            </h2>
          </div>
          <button
            type="button"
            onClick={handleCreate}
            disabled={creating}
            className="rounded-full bg-[#0D1F1A] px-4 py-2 text-xs font-bold text-white transition hover:bg-[#0F9D7A] disabled:opacity-50"
          >
            {creating ? 'Creating...' : '+ New'}
          </button>
        </div>

        {sessions.length === 0 ? (
          <EmptyState
            title="No sessions"
            description="Create a new session to start a persistent conversation."
          />
        ) : (
          <div className="space-y-2.5">
            {sessions.map(s => (
              <SessionCard
                key={s.id}
                session={s}
                isSelected={selected?.session?.id === s.id}
                onOpen={openSession}
                onDelete={handleDelete}
              />
            ))}
          </div>
        )}
      </div>

      {/* Right conversation history */}
      <div className="lg:col-span-8">
        {detailLoading ? (
          <Loading message="Loading conversation history..." />
        ) : selected ? (
          <motion.div
            key={selected.session.id}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass-card p-6 sm:p-8"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#0D1F1A]/10 pb-4">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
                  Conversation History
                </span>
                <h3 className="mt-1 text-xl font-bold text-[#0D1F1A]">
                  {selected.session.title || 'Untitled Session'}
                </h3>
              </div>
              <span className="rounded-full border border-[#0D1F1A]/12 bg-white px-3 py-1 text-xs font-semibold text-[#0D1F1A]/70">
                {selected.messages?.length || 0} turns
              </span>
            </div>

            {!selected.messages || selected.messages.length === 0 ? (
              <div className="mt-6">
                <EmptyState
                  title="No messages yet"
                  description="Ask questions in this session from the RAG Q&A page to build history."
                />
              </div>
            ) : (
              <div className="mt-6 space-y-5">
                {selected.messages.map(m => (
                  <div
                    key={m.id}
                    className="rounded-2xl border border-[#0D1F1A]/10 bg-white/85 p-5 shadow-sm"
                  >
                    <div className="text-[11px] font-semibold text-[#0D1F1A]/45">
                      {m.created_at ? new Date(m.created_at).toLocaleString() : ''}
                    </div>
                    <div className="mt-2 rounded-xl bg-[#0D1F1A]/[0.04] px-4 py-2.5 text-sm font-semibold text-[#0D1F1A]">
                      <span className="mr-2 text-[#0F9D7A]">Q:</span>
                      {m.question}
                    </div>
                    <div className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-[#0D1F1A]/85">
                      <span className="mr-2 font-bold text-[#0D1F1A]">A:</span>
                      {m.answer}
                    </div>
                    {m.sources && m.sources.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5 border-t border-[#0D1F1A]/8 pt-3">
                        {m.sources.map((src, idx) => (
                          <span
                            key={`${src}-${idx}`}
                            className="rounded-full border border-[#0F9D7A]/25 bg-[#0F9D7A]/[0.06] px-2.5 py-0.5 text-[11px] font-semibold text-[#0F9D7A]"
                          >
                            {src}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </motion.div>
        ) : (
          <EmptyState
            title="Select a session"
            description="Choose a session from the left to inspect its full Q&A history and source citations."
          />
        )}
      </div>
    </div>
  )
}
