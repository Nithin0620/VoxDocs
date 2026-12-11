import React, { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { askQuestion, askQuestionWithSession, getAllSessions } from '../api'
import Loading from '../components/Loading'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'

export default function AskPage() {
  const [question, setQuestion] = useState('')
  const [sessionId, setSessionId] = useState('')
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [answer, setAnswer] = useState(null)

  useEffect(() => {
    getAllSessions()
      .then(data => {
        if (Array.isArray(data)) setSessions(data)
      })
      .catch(() => {})
  }, [])

  async function handleAsk(e) {
    e.preventDefault()
    if (!question.trim()) return setError('Please enter a question.')
    setLoading(true)
    setError(null)
    setAnswer(null)
    try {
      const resp = await askQuestion(question, false)
      setAnswer(resp)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleAskWithSession(e) {
    e.preventDefault()
    if (!question.trim()) return setError('Please enter a question.')
    if (!sessionId.trim()) return setError('Please select or enter a session ID.')
    setLoading(true)
    setError(null)
    setAnswer(null)
    try {
      const resp = await askQuestionWithSession(sessionId.trim(), question, false)
      setAnswer(resp)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <motion.form
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
        onSubmit={handleAsk}
        className="glass-card p-6 sm:p-8"
      >
        <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#0F9D7A]">
              Step 03 · Grounded RAG
            </span>
            <h2 className="mt-1 text-2xl font-bold tracking-tight text-[#0D1F1A]">
              Ask Your Documents
            </h2>
          </div>
          <span className="inline-flex w-fit items-center gap-1.5 rounded-full border border-[#0D1F1A]/12 bg-white px-3 py-1 text-[11px] font-bold text-[#0D1F1A]/70">
            <span className="h-1.5 w-1.5 rounded-full bg-[#0F9D7A]" />
            Groq + Qdrant
          </span>
        </div>

        <label className="mt-5 block">
          <span className="mb-2 block text-xs font-bold uppercase tracking-[0.14em] text-[#0D1F1A]/70">
            Your Question
          </span>
          <textarea
            value={question}
            onChange={e => setQuestion(e.target.value)}
            rows={4}
            placeholder="e.g., Summarize the termination clause and notice period in section four..."
            className="w-full rounded-2xl border border-[#0D1F1A]/12 bg-white/90 p-4 text-sm text-[#0D1F1A] outline-none transition placeholder:text-[#0D1F1A]/35 focus:border-[#0F9D7A] focus:ring-4 focus:ring-[#0F9D7A]/12"
          />
        </label>

        <div className="mt-4 grid gap-3 sm:grid-cols-12">
          <div className="sm:col-span-5">
            {sessions.length > 0 ? (
              <select
                value={sessionId}
                onChange={e => setSessionId(e.target.value)}
                className="w-full rounded-full border border-[#0D1F1A]/12 bg-white px-4 py-2.5 text-xs font-semibold text-[#0D1F1A] outline-none focus:border-[#0F9D7A]"
              >
                <option value="">Select session (optional)</option>
                {sessions.map(s => (
                  <option key={s.id} value={s.id}>
                    {s.title || s.id}
                  </option>
                ))}
              </select>
            ) : (
              <input
                placeholder="Session ID (optional)"
                value={sessionId}
                onChange={e => setSessionId(e.target.value)}
                className="w-full rounded-full border border-[#0D1F1A]/12 bg-white px-4 py-2.5 text-xs font-semibold text-[#0D1F1A] outline-none placeholder:text-[#0D1F1A]/40 focus:border-[#0F9D7A]"
              />
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2.5 sm:col-span-7 sm:justify-end">
            <button
              type="button"
              onClick={handleAskWithSession}
              disabled={loading}
              className="rounded-full border border-[#0D1F1A]/15 bg-white px-5 py-2.5 text-xs font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A] disabled:opacity-50"
            >
              Ask in Session
            </button>
            <button
              type="submit"
              disabled={loading}
              className="rounded-full bg-[#0D1F1A] px-6 py-2.5 text-xs font-bold text-white shadow-[0_12px_28px_rgba(13,31,26,0.16)] transition hover:-translate-y-0.5 hover:bg-[#0F9D7A] disabled:opacity-50"
            >
              {loading ? 'Synthesizing...' : 'Ask Documents'}
            </button>
          </div>
        </div>
      </motion.form>

      {loading && <Loading message="Retrieving vector chunks & synthesizing answer..." />}
      {error && <ErrorMessage error={error} />}

      {answer ? (
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-card p-6 sm:p-8"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
              Grounded Answer
            </span>
            {answer.confidence !== undefined && answer.confidence !== null && (
              <span className="rounded-full border border-[#0F9D7A]/30 bg-[#0F9D7A]/10 px-3 py-0.5 text-xs font-bold text-[#0F9D7A]">
                Confidence {Math.round(Number(answer.confidence) * 100)}%
              </span>
            )}
          </div>

          <div className="mt-4 whitespace-pre-wrap text-[15px] leading-relaxed text-[#0D1F1A]/90">
            {answer.answer}
          </div>

          <div className="mt-6 border-t border-[#0D1F1A]/10 pt-4">
            <div className="text-[11px] font-bold uppercase tracking-wider text-[#0D1F1A]/50">
              Retrieved Sources
            </div>
            <div className="mt-2 flex flex-wrap gap-2">
              {answer.sources && answer.sources.length ? (
                answer.sources.map((src, idx) => (
                  <span
                    key={`${src}-${idx}`}
                    className="rounded-full border border-[#0D1F1A]/12 bg-white px-3 py-1 text-xs font-semibold text-[#0D1F1A]"
                  >
                    {src}
                  </span>
                ))
              ) : (
                <span className="text-xs text-[#0D1F1A]/50">No external sources listed</span>
              )}
            </div>
          </div>
        </motion.div>
      ) : (
        !loading && (
          <EmptyState
            title="Ready for your question"
            description="Ask anything across your uploaded PDFs. VoxDocs retrieves matching vector chunks and cites its sources."
          />
        )
      )}
    </div>
  )
}
