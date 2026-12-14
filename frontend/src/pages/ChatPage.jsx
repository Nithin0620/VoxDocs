import React, { useEffect, useRef, useState } from 'react'
import { motion } from 'framer-motion'
import { Link } from 'react-router-dom'
import {
  askQuestionWithSession,
  createSession,
  deleteSession,
  getAllSessions,
  getSessionHistory,
  speechToText,
} from '../api'
import { useAuth } from '../context/AuthContext'
import { useRecorder } from '../hooks/useRecorder'
import Loading from '../components/Loading'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'
import ChatMessage from '../components/ChatMessage'

const SUGGESTIONS = [
  'Summarize the key obligations in my documents.',
  'What are the termination and notice periods?',
  'List the important dates and deadlines.',
]

function deriveTitle(text) {
  const clean = (text || '').replace(/\s+/g, ' ').trim()
  if (!clean) return 'New Conversation'
  return clean.length > 60 ? `${clean.slice(0, 57)}…` : clean
}

function formatWhen(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  const today = new Date()
  if (date.toDateString() === today.toDateString()) {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  }
  return date.toLocaleDateString()
}

export default function ChatPage() {
  const { pushToast } = useAuth()
  const recorder = useRecorder()
  const [sessions, setSessions] = useState([])
  const [activeId, setActiveId] = useState('')
  const [session, setSession] = useState(null)
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [loadingSessions, setLoadingSessions] = useState(true)
  const [historyLoading, setHistoryLoading] = useState(false)
  const [asking, setAsking] = useState(false)
  const [transcribing, setTranscribing] = useState(false)
  const [error, setError] = useState(null)

  const activeIdRef = useRef('')
  const composerRef = useRef(null)
  const endRef = useRef(null)

  useEffect(() => {
    activeIdRef.current = activeId
  }, [activeId])

  useEffect(() => {
    let cancelled = false
    async function load() {
      setLoadingSessions(true)
      try {
        const data = await getAllSessions()
        if (cancelled) return
        const list = Array.isArray(data) ? data : []
        setSessions(list)
        if (list.length) {
          setActiveId(previous => (list.some(item => item.id === previous) ? previous : list[0].id))
        }
      } catch (err) {
        if (!cancelled) setError(err.message)
      } finally {
        if (!cancelled) setLoadingSessions(false)
      }
    }
    load()
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    if (!activeId) {
      setSession(null)
      setMessages([])
      return () => {
        cancelled = true
      }
    }

    setHistoryLoading(true)
    getSessionHistory(activeId)
      .then(data => {
        if (cancelled) return
        setSession(data.session || null)
        setMessages(Array.isArray(data.messages) ? data.messages : [])
        setError(null)
      })
      .catch(err => {
        if (cancelled) return
        setError(err.message)
        if (/not found/i.test(err.message)) {
          setSessions(previous => previous.filter(item => item.id !== activeId))
          setActiveId('')
        }
      })
      .finally(() => {
        if (!cancelled) setHistoryLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [activeId])

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages.length, asking, historyLoading])

  function startNewChat() {
    setActiveId('')
    setSession(null)
    setMessages([])
    setError(null)
    setQuestion('')
    composerRef.current?.focus()
  }

  async function handleDelete(id) {
    if (!window.confirm('Delete this conversation and all of its messages?')) return
    try {
      await deleteSession(id)
      const remaining = sessions.filter(item => item.id !== id)
      setSessions(remaining)
      if (activeId === id) {
        setActiveId(remaining[0]?.id || '')
      }
      pushToast({ type: 'success', title: 'Conversation deleted', message: 'The chat history has been removed.' })
    } catch (err) {
      pushToast({ type: 'error', title: 'Delete failed', message: err.message })
    }
  }

  async function sendQuestion(rawText) {
    const text = (rawText ?? question).trim()
    if (!text || asking) return
    setAsking(true)
    setError(null)
    let sessionId = activeId

    try {
      let createdSession = null
      if (!sessionId) {
        createdSession = await createSession(deriveTitle(text))
        sessionId = createdSession.id
        setSessions(previous => [createdSession, ...previous.filter(item => item.id !== createdSession.id)])
      }

      const response = await askQuestionWithSession(sessionId, text, false)
      const turn = {
        id: `local-${Date.now()}`,
        question: text,
        answer: response.answer,
        sources: response.sources || [],
        confidence: response.confidence ?? 0,
        created_at: new Date().toISOString(),
      }

      if (createdSession) {
        setActiveId(sessionId)
        setSession(createdSession)
      } else if (activeIdRef.current === sessionId) {
        setMessages(previous => [...previous, turn])
      }

      setQuestion('')
      const now = new Date().toISOString()
      setSessions(previous => {
        const updated = previous.map(item =>
          item.id === sessionId
            ? {
                ...item,
                title: item.title === 'New Conversation' ? deriveTitle(text) : item.title,
                updated_at: now,
              }
            : item,
        )
        return [...updated].sort((a, b) => new Date(b.updated_at || 0) - new Date(a.updated_at || 0))
      })
    } catch (err) {
      setError(err.message)
      pushToast({ type: 'error', title: 'Could not answer', message: err.message })
    } finally {
      setAsking(false)
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    await sendQuestion()
  }

  async function handleMic() {
    setError(null)
    if (recorder.recording) {
      const file = await recorder.stop()
      if (!file) return
      setTranscribing(true)
      try {
        const transcript = await speechToText(file)
        const text = transcript.text?.trim()
        if (!text) throw new Error('No speech was detected. Please try again.')
        setQuestion(text)
        setTranscribing(false)
        await sendQuestion(text)
      } catch (err) {
        setError(err.message)
      } finally {
        setTranscribing(false)
      }
      return
    }
    await recorder.start()
  }

  const busy = asking || transcribing || recorder.recording
  const activeSession = sessions.find(item => item.id === activeId) || session
  const messagesCount = messages.length

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
      <aside className="lg:col-span-3">
        <div className="glass-panel flex max-h-56 flex-col p-4 lg:max-h-[70vh]">
          <div className="flex items-center justify-between gap-2">
            <div>
              <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
                Conversations
              </span>
              <h2 className="text-lg font-bold text-[#0D1F1A]">Chats ({sessions.length})</h2>
            </div>
            <button
              type="button"
              onClick={startNewChat}
              disabled={asking || transcribing}
              className="rounded-full bg-[#0D1F1A] px-3.5 py-1.5 text-xs font-bold text-white transition hover:bg-[#0F9D7A] disabled:opacity-50"
            >
              + New
            </button>
          </div>

          <div className="mt-3 min-h-0 flex-1 space-y-2 overflow-y-auto pr-1">
            {loadingSessions ? (
              <div className="py-6 text-center text-xs font-semibold text-[#0D1F1A]/50">
                Loading conversations…
              </div>
            ) : sessions.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-[#0D1F1A]/15 bg-white/60 p-4 text-xs text-[#0D1F1A]/55">
                No conversations yet. Ask a question to start one automatically.
              </div>
            ) : (
              sessions.map(item => {
                const isActive = item.id === activeId
                return (
                  <div
                    key={item.id}
                    className={`group flex items-start gap-2 rounded-2xl border px-3 py-2.5 transition ${
                      isActive
                        ? 'border-[#0F9D7A] bg-[#0F9D7A]/[0.07]'
                        : 'border-[#0D1F1A]/10 bg-white/70 hover:border-[#0F9D7A]/40'
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => setActiveId(item.id)}
                      disabled={asking || transcribing}
                      className="min-w-0 flex-1 text-left disabled:opacity-60"
                      aria-current={isActive ? 'true' : undefined}
                    >
                      <div className="truncate text-xs font-bold text-[#0D1F1A]">
                        {item.title || 'Untitled Session'}
                      </div>
                      <div className="mt-0.5 text-[10px] font-semibold uppercase tracking-wider text-[#0D1F1A]/45">
                        {formatWhen(item.updated_at || item.created_at)}
                      </div>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(item.id)}
                      aria-label={`Delete conversation ${item.title || ''}`}
                      className="rounded-full px-1.5 py-0.5 text-xs font-bold text-[#0D1F1A]/35 transition hover:bg-rose-50 hover:text-rose-600"
                    >
                      ×
                    </button>
                  </div>
                )
              })
            )}
          </div>
        </div>
      </aside>

      <section className="lg:col-span-9">
        <div className="glass-card flex min-h-[70vh] flex-col p-4 sm:p-6">
          <header className="flex flex-wrap items-center justify-between gap-2 border-b border-[#0D1F1A]/10 pb-3">
            <div className="min-w-0">
              <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
                {activeId ? 'Conversation' : 'New conversation'}
              </span>
              <h2 className="truncate text-xl font-bold tracking-tight text-[#0D1F1A]">
                {activeSession?.title || 'Ask your documents'}
              </h2>
            </div>
            <span className="rounded-full border border-[#0D1F1A]/12 bg-white px-3 py-1 text-[11px] font-bold text-[#0D1F1A]/60">
              {messagesCount} {messagesCount === 1 ? 'turn' : 'turns'}
            </span>
          </header>

          <div
            role="log"
            aria-live="polite"
            aria-label="Conversation messages"
            className="min-h-0 flex-1 space-y-5 overflow-y-auto py-4"
          >
            {historyLoading ? (
              <Loading message="Loading conversation…" />
            ) : messages.length === 0 ? (
              <div className="space-y-4">
                <EmptyState
                  title="Ask anything across your PDFs"
                  description="Grounded answers with source citations. A conversation is created automatically on your first question."
                  action={
                    <Link
                      to="/upload"
                      className="inline-flex rounded-full bg-[#0D1F1A] px-5 py-2.5 text-xs font-bold text-white transition hover:bg-[#0F9D7A]"
                    >
                      Upload your first PDF
                    </Link>
                  }
                />
                <div className="flex flex-wrap justify-center gap-2">
                  {SUGGESTIONS.map(suggestion => (
                    <button
                      key={suggestion}
                      type="button"
                      onClick={() => sendQuestion(suggestion)}
                      disabled={asking}
                      className="rounded-full border border-[#0D1F1A]/12 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#0D1F1A]/70 transition hover:border-[#0F9D7A] hover:text-[#0F9D7A] disabled:opacity-50"
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((message, index) => (
                <ChatMessage key={message.id || `turn-${index}`} message={message} index={index} />
              ))
            )}

            {asking && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="flex items-center gap-2 text-xs font-semibold text-[#0D1F1A]/55"
              >
                <span className="h-2 w-2 animate-pulse rounded-full bg-[#0F9D7A]" />
                Retrieving chunks and synthesizing answer…
              </motion.div>
            )}
            <div ref={endRef} />
          </div>

          {error && (
            <div className="pb-3">
              <ErrorMessage error={error} />
            </div>
          )}

          {recorder.recording && (
            <div aria-live="polite" className="mb-3 flex items-center gap-3 rounded-xl border border-[#0F9D7A]/25 bg-[#0F9D7A]/[0.06] px-3 py-2">
              <span className="text-[11px] font-bold uppercase tracking-wider text-[#0F9D7A]">
                Listening · {recorder.elapsed}s
              </span>
              <span className="h-1.5 flex-1 overflow-hidden rounded-full bg-white">
                <span
                  className="block h-full rounded-full bg-[#0F9D7A] transition-[width] duration-100"
                  style={{ width: `${Math.max(6, recorder.level * 100)}%` }}
                />
              </span>
              <button
                type="button"
                onClick={recorder.cancel}
                className="text-[11px] font-bold text-[#0D1F1A]/60 hover:text-red-600"
              >
                Cancel
              </button>
            </div>
          )}
          {!recorder.recording && recorder.error && (
            <p className="mb-3 text-xs font-semibold text-red-600">{recorder.error}</p>
          )}

          <form onSubmit={handleSubmit} className="border-t border-[#0D1F1A]/10 pt-3">
            <label htmlFor="chat-question" className="sr-only">
              Ask a question
            </label>
            <div className="flex items-end gap-2">
              <textarea
                id="chat-question"
                ref={composerRef}
                value={question}
                onChange={event => setQuestion(event.target.value)}
                onKeyDown={event => {
                  if (event.key === 'Enter' && !event.shiftKey) {
                    event.preventDefault()
                    handleSubmit(event)
                  }
                }}
                rows={2}
                placeholder="Ask a question about your documents… (Enter to send, Shift+Enter for a new line)"
                className="min-h-[52px] flex-1 resize-none rounded-2xl border border-[#0D1F1A]/12 bg-white/90 px-3.5 py-2.5 text-sm text-[#0D1F1A] outline-none transition placeholder:text-[#0D1F1A]/35 focus:border-[#0F9D7A] focus:ring-4 focus:ring-[#0F9D7A]/12"
              />
              <button
                type="button"
                onClick={handleMic}
                disabled={asking || transcribing}
                aria-pressed={recorder.recording}
                aria-label={recorder.recording ? 'Stop recording and ask' : 'Ask with your voice'}
                className={`flex h-[52px] w-[52px] shrink-0 items-center justify-center rounded-2xl border transition disabled:opacity-50 ${
                  recorder.recording
                    ? 'border-red-300 bg-red-50 text-red-600'
                    : 'border-[#0D1F1A]/12 bg-white text-[#0D1F1A] hover:border-[#0F9D7A] hover:text-[#0F9D7A]'
                }`}
              >
                <span
                  className={`h-2.5 w-2.5 rounded-full ${recorder.recording ? 'animate-pulse bg-red-500' : 'bg-[#0F9D7A]'}`}
                />
              </button>
              <button
                type="submit"
                disabled={busy || !question.trim()}
                className="h-[52px] shrink-0 rounded-2xl bg-[#0D1F1A] px-5 text-xs font-bold text-white shadow-[0_12px_28px_rgba(13,31,26,0.16)] transition hover:bg-[#0F9D7A] disabled:cursor-not-allowed disabled:opacity-50"
              >
                {asking ? 'Sending…' : transcribing ? 'Transcribing…' : 'Send'}
              </button>
            </div>
            <p className="mt-2 text-[10px] font-semibold uppercase tracking-wider text-[#0D1F1A]/40">
              Answers are grounded in your indexed PDFs and include source citations.
            </p>
          </form>
        </div>
      </section>
    </div>
  )
}
