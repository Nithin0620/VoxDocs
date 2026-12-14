import React, { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import {
  askQuestionWithSession,
  createSession,
  downloadAudio,
  getAllSessions,
  speechToText,
  textToSpeech,
} from '../api'
import Loading from '../components/Loading'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'
import { useRecorder } from '../hooks/useRecorder'

const STUDIO_BARS = [28, 62, 40, 88, 52, 96, 44, 78, 36, 84, 56, 42, 70, 32]
const METER_BARS = Array.from({ length: 22 }, (_, index) => 22 + ((index * 37) % 70))

function getFilename(audioUrl) {
  if (!audioUrl) return null
  return audioUrl.split('/').filter(Boolean).pop() || null
}

export default function VoicePage() {
  const [audioFile, setAudioFile] = useState(null)
  const [transcript, setTranscript] = useState(null)
  const [answer, setAnswer] = useState(null)
  const [ttsText, setTtsText] = useState('')
  const [ttsResult, setTtsResult] = useState(null)
  const [sessions, setSessions] = useState([])
  const [sessionId, setSessionId] = useState('')
  const [working, setWorking] = useState(false)
  const [status, setStatus] = useState('')
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)
  const [answerAudioUrl, setAnswerAudioUrl] = useState(null)
  const [ttsAudioUrl, setTtsAudioUrl] = useState(null)
  const recorder = useRecorder()

  useEffect(() => {
    getAllSessions()
      .then(data => {
        if (Array.isArray(data)) {
          setSessions(data)
          if (data.length) setSessionId(previous => previous || data[0].id)
        }
      })
      .catch(() => {})
  }, [])

  useEffect(
    () => () => {
      if (answerAudioUrl) URL.revokeObjectURL(answerAudioUrl)
    },
    [answerAudioUrl],
  )

  useEffect(
    () => () => {
      if (ttsAudioUrl) URL.revokeObjectURL(ttsAudioUrl)
    },
    [ttsAudioUrl],
  )

  function setAnswerAudioBlob(url) {
    setAnswerAudioUrl(previous => {
      if (previous) URL.revokeObjectURL(previous)
      return url
    })
  }

  function setTtsAudioBlob(url) {
    setTtsAudioUrl(previous => {
      if (previous) URL.revokeObjectURL(previous)
      return url
    })
  }

  async function transcribeFile(file, { autoAsk = false } = {}) {
    setWorking(true)
    setStatus('Transcribing your recording…')
    setError(null)
    setNotice(null)
    try {
      const response = await speechToText(file)
      setTranscript(response)
      setTtsText(response.text || '')
      if (autoAsk) await askAndSpeak(response.text || '')
    } catch (err) {
      setError(err.message)
    } finally {
      setWorking(false)
      setStatus('')
    }
  }

  async function ensureSession() {
    if (sessionId) return sessionId
    const session = await createSession('Voice conversation')
    setSessions(previous => [session, ...previous])
    setSessionId(session.id)
    return session.id
  }

  async function askAndSpeak(text) {
    if (!text || !text.trim()) {
      setError('Record or type a question first.')
      return
    }
    setWorking(true)
    setError(null)
    setNotice(null)
    setAnswer(null)
    setTtsResult(null)
    setAnswerAudioBlob(null)
    try {
      const activeSession = await ensureSession()
      setStatus('Searching your documents…')
      const response = await askQuestionWithSession(activeSession, text.trim(), false)
      setAnswer(response)

      if (response.answer) {
        setStatus('Synthesizing spoken answer…')
        try {
          const speech = await textToSpeech(response.answer)
          setTtsResult(speech)
          const filename = getFilename(speech.audio_url)
          if (filename) {
            const url = await downloadAudio(filename)
            setAnswerAudioBlob(url)
          }
        } catch (ttsError) {
          setNotice(`Answer ready, but audio could not be generated: ${ttsError.message}`)
        }
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setWorking(false)
      setStatus('')
    }
  }

  async function handleRecord() {
    setError(null)
    setNotice(null)
    if (recorder.recording) {
      const file = await recorder.stop()
      if (file) await transcribeFile(file, { autoAsk: true })
      return
    }
    setAnswer(null)
    setTranscript(null)
    setAnswerAudioBlob(null)
    await recorder.start()
  }

  function handleAudioChange(event) {
    setAudioFile(event.target.files?.[0] || null)
    setTranscript(null)
    setError(null)
  }

  async function handleTranscribe(event) {
    event.preventDefault()
    if (!audioFile) return setError('Please select an audio file.')
    await transcribeFile(audioFile)
  }

  async function handleTts(event) {
    event.preventDefault()
    if (!ttsText.trim()) return setError('Enter text to synthesize.')
    setWorking(true)
    setError(null)
    setNotice(null)
    setTtsResult(null)
    try {
      const response = await textToSpeech(ttsText)
      setTtsResult(response)
      const filename = getFilename(response.audio_url)
      if (filename) {
        const url = await downloadAudio(filename)
        setTtsAudioBlob(url)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setWorking(false)
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      {working && <Loading message={status || 'Processing acoustic stream...'} />}
      {error && <ErrorMessage error={error} />}
      {notice && (
        <div className="rounded-2xl border border-amber-300/60 bg-amber-50 px-4 py-3 text-sm font-semibold text-amber-800">
          {notice}
        </div>
      )}

      {/* Hands-free: record → transcribe → ask → speak */}
      <motion.section
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
        className="glass-card p-6 sm:p-8"
      >
        <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-xl">
            <span className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#0F9D7A]">
              Hands-free · Ask &amp; Speak
            </span>
            <h2 className="mt-1 text-2xl font-bold tracking-tight text-[#0D1F1A]">
              Speak your question, hear the answer
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[#0D1F1A]/65">
              Press record, ask naturally, then stop. VoxDocs transcribes, answers from
              your PDFs, and plays the response back.
            </p>

            <div className="mt-5 flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={handleRecord}
                disabled={working}
                aria-pressed={recorder.recording}
                aria-label={recorder.recording ? 'Stop recording' : 'Start recording'}
                className={`inline-flex items-center gap-2.5 rounded-full px-5 py-3 text-xs font-bold uppercase tracking-wider text-white shadow-sm transition disabled:opacity-50 ${
                  recorder.recording
                    ? 'bg-red-500 hover:bg-red-600'
                    : 'bg-[#0D1F1A] hover:bg-[#0F9D7A]'
                }`}
              >
                <span
                  className={`h-2.5 w-2.5 rounded-full ${recorder.recording ? 'animate-pulse bg-white' : 'bg-[#0F9D7A]'}`}
                />
                {recorder.recording ? 'Stop & Ask' : 'Record Question'}
              </button>

              {recorder.recording && (
                <button
                  type="button"
                  onClick={recorder.cancel}
                  className="rounded-full border border-[#0D1F1A]/15 bg-white px-4 py-3 text-xs font-bold text-[#0D1F1A] transition hover:border-red-300 hover:text-red-600"
                >
                  Cancel
                </button>
              )}

              <label className="inline-flex items-center gap-2 text-xs font-semibold text-[#0D1F1A]/70">
                <span>Session</span>
                <select
                  value={sessionId}
                  onChange={event => setSessionId(event.target.value)}
                  className="max-w-[190px] rounded-full border border-[#0D1F1A]/12 bg-white px-3 py-2 text-xs font-semibold text-[#0D1F1A] outline-none focus:border-[#0F9D7A]"
                >
                  <option value="">New voice conversation</option>
                  {sessions.map(session => (
                    <option key={session.id} value={session.id}>
                      {session.title || session.id}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            {(recorder.recording || recorder.error) && (
              <div aria-live="polite" className="mt-4">
                {recorder.recording ? (
                  <div className="flex items-center gap-3 rounded-2xl border border-[#0F9D7A]/30 bg-[#0F9D7A]/[0.06] px-4 py-3">
                    <span className="text-[11px] font-bold uppercase tracking-wider text-[#0F9D7A]">
                      Listening · {recorder.elapsed}s
                    </span>
                    <div className="flex h-8 flex-1 items-end gap-1">
                      {METER_BARS.map((height, index) => (
                        <span
                          key={index}
                          className="flex-1 rounded-full bg-[#0F9D7A] transition-[height] duration-100"
                          style={{ height: `${Math.max(8, height * recorder.level)}%` }}
                        />
                      ))}
                    </div>
                  </div>
                ) : (
                  <p className="text-xs font-semibold text-red-600">{recorder.error}</p>
                )}
              </div>
            )}
          </div>

          <div className="flex h-32 w-32 shrink-0 items-center justify-center self-center rounded-full border border-[#0F9D7A]/25 bg-white/70">
            <motion.div
              animate={
                recorder.recording
                  ? { scale: [1, 1.12 + recorder.level * 0.25, 1] }
                  : { scale: [1, 1.04, 1] }
              }
              transition={{ duration: recorder.recording ? 0.9 : 2.6, repeat: Infinity }}
              className="flex h-24 w-24 items-center justify-center rounded-full bg-[#0D1F1A] text-white"
            >
              <svg viewBox="0 0 24 24" className="h-8 w-8" fill="none" stroke="currentColor" strokeWidth="1.8">
                <rect x="9" y="3" width="6" height="11" rx="3" />
                <path d="M5 11a7 7 0 0 0 14 0" />
                <line x1="12" y1="18" x2="12" y2="21" />
              </svg>
            </motion.div>
          </div>
        </div>

        {transcript && (
          <div
            aria-live="polite"
            className="mt-6 rounded-2xl border border-[#0F9D7A]/30 bg-[#0F9D7A]/[0.06] p-4"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-bold uppercase tracking-wider text-[#0F9D7A]">
              <span>Live Transcript</span>
              <span>
                {transcript.language} · {transcript.duration}s
              </span>
            </div>
            <p className="mt-2 text-sm leading-relaxed text-[#0D1F1A]">{transcript.text}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => askAndSpeak(transcript.text || '')}
                disabled={working}
                className="rounded-full border border-[#0D1F1A]/15 bg-white px-3.5 py-1.5 text-[11px] font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A] disabled:opacity-50"
              >
                Ask this question &amp; speak
              </button>
              <button
                type="button"
                onClick={() => setTtsText(transcript.text || '')}
                className="rounded-full border border-[#0D1F1A]/15 bg-white px-3.5 py-1.5 text-[11px] font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A]"
              >
                Copy to Text-to-Speech →
              </button>
            </div>
          </div>
        )}

        {answer && (
          <div aria-live="polite" className="mt-4 rounded-2xl border border-[#0D1F1A]/12 bg-white/90 p-4 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-[11px] font-bold uppercase tracking-wider text-[#0F9D7A]">
                Spoken Answer
              </span>
              {answer.confidence !== undefined && answer.confidence !== null && (
                <span className="rounded-full border border-[#0F9D7A]/30 bg-[#0F9D7A]/10 px-3 py-0.5 text-[11px] font-bold text-[#0F9D7A]">
                  Confidence {Math.round(Number(answer.confidence) * 100)}%
                </span>
              )}
            </div>
            <div className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-[#0D1F1A]/90">
              {answer.answer}
            </div>
            {answerAudioUrl && (
              <audio src={answerAudioUrl} controls autoPlay className="mt-3 w-full" />
            )}
          </div>
        )}
      </motion.section>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Whisper Speech-to-Text Studio */}
        <motion.section
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="glass-card flex flex-col justify-between p-6 sm:p-8"
        >
          <div>
            <div className="flex items-center justify-between">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#0F9D7A]">
                  Voice In · OpenAI Whisper
                </span>
                <h2 className="mt-1 text-2xl font-bold tracking-tight text-[#0D1F1A]">
                  Speech to Text
                </h2>
              </div>

              <div className="relative flex h-12 w-12 items-center justify-center rounded-full border border-[#0F9D7A]/35 bg-white">
                <motion.span
                  animate={{ scale: [1, 1.45, 1], opacity: [0.5, 0, 0.5] }}
                  transition={{ duration: 2.2, repeat: Infinity }}
                  className="absolute inset-0 rounded-full border border-[#0F9D7A]"
                />
                <svg viewBox="0 0 24 24" className="h-5 w-5 text-[#0D1F1A]" fill="none" stroke="currentColor" strokeWidth="2">
                  <rect x="9" y="3" width="6" height="11" rx="3" />
                  <path d="M5 11a7 7 0 0 0 14 0" />
                  <line x1="12" y1="18" x2="12" y2="21" />
                </svg>
              </div>
            </div>

            <form onSubmit={handleTranscribe} className="mt-6 space-y-4">
              <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border border-dashed border-[#0D1F1A]/15 bg-[#0D1F1A]/[0.02] p-6 text-center transition hover:border-[#0F9D7A]">
                <input onChange={handleAudioChange} type="file" accept="audio/*" className="sr-only" />
                <div className="text-sm font-bold text-[#0D1F1A]">
                  {audioFile ? audioFile.name : 'Select an audio file (MP3, WAV, M4A, WebM, OGG)'}
                </div>
                <div className="mt-1 text-xs text-[#0D1F1A]/55">
                  {audioFile
                    ? `${(audioFile.size / 1024).toFixed(1)} KB ready`
                    : 'Click to browse an existing recording'}
                </div>
              </label>

              <button
                type="submit"
                disabled={working || !audioFile}
                className="w-full rounded-full bg-[#0D1F1A] px-5 py-3 text-xs font-bold uppercase tracking-wider text-white shadow-sm transition hover:bg-[#0F9D7A] disabled:opacity-50"
              >
                Transcribe Audio
              </button>
            </form>
          </div>

          <div className="mt-6">
            {transcript ? (
              <div className="rounded-2xl border border-[#0F9D7A]/30 bg-[#0F9D7A]/[0.06] p-4">
                <div className="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-[#0F9D7A]">
                  <span>Transcript</span>
                  <span>
                    {transcript.language} · {transcript.duration}s
                  </span>
                </div>
                <div className="mt-2 text-sm leading-relaxed text-[#0D1F1A]">
                  {transcript.text}
                </div>
              </div>
            ) : (
              <EmptyState
                title="No transcript yet"
                description="Record above or upload an audio clip to transcribe speech with Whisper."
              />
            )}
          </div>
        </motion.section>

        {/* ElevenLabs Text-to-Speech Studio */}
        <motion.section
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45, delay: 0.08 }}
          className="glass-card flex flex-col justify-between p-6 sm:p-8"
        >
          <div>
            <div className="flex items-center justify-between">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#0F9D7A]">
                  Voice Out · ElevenLabs
                </span>
                <h2 className="mt-1 text-2xl font-bold tracking-tight text-[#0D1F1A]">
                  Text to Speech
                </h2>
              </div>

              <div className="flex h-8 items-end gap-1 rounded-xl border border-[#0D1F1A]/10 bg-white px-2.5 py-1.5">
                {STUDIO_BARS.slice(0, 7).map((height, index) => (
                  <motion.span
                    key={index}
                    animate={{ height: [`${height * 0.35}%`, `${height}%`, `${height * 0.4}%`] }}
                    transition={{
                      duration: 1.0 + (index % 3) * 0.2,
                      repeat: Infinity,
                      ease: 'easeInOut',
                      delay: index * 0.06,
                    }}
                    className={`w-1 rounded-full ${index % 2 === 0 ? 'bg-[#0F9D7A]' : 'bg-[#0D1F1A]'}`}
                  />
                ))}
              </div>
            </div>

            <form onSubmit={handleTts} className="mt-6 space-y-4">
              <label className="block">
                <span className="sr-only">Text to synthesize</span>
                <textarea
                  value={ttsText}
                  onChange={event => setTtsText(event.target.value)}
                  rows={5}
                  placeholder="Paste a document summary or answer to synthesize studio-grade spoken audio..."
                  className="w-full rounded-2xl border border-[#0D1F1A]/12 bg-white/90 p-4 text-sm text-[#0D1F1A] outline-none transition placeholder:text-[#0D1F1A]/35 focus:border-[#0F9D7A] focus:ring-4 focus:ring-[#0F9D7A]/12"
                />
              </label>
              <button
                type="submit"
                disabled={working || !ttsText.trim()}
                className="w-full rounded-full bg-[#0D1F1A] px-5 py-3 text-xs font-bold uppercase tracking-wider text-white shadow-sm transition hover:bg-[#0F9D7A] disabled:opacity-50"
              >
                Synthesize Speech
              </button>
            </form>
          </div>

          <div className="mt-6">
            {ttsResult ? (
              <div className="rounded-2xl border border-[#0D1F1A]/12 bg-white/90 p-4 shadow-sm">
                <div className="text-[11px] font-bold uppercase tracking-wider text-[#0F9D7A]">
                  Generated Audio Stream
                </div>
                <div className="mt-1.5 line-clamp-3 text-xs leading-relaxed text-[#0D1F1A]/75">
                  {ttsResult.text}
                </div>
                {ttsAudioUrl && (
                  <audio src={ttsAudioUrl} controls className="mt-3 w-full" />
                )}
              </div>
            ) : (
              <EmptyState
                title="No synthesized audio yet"
                description="Enter text above and click Synthesize Speech to stream ElevenLabs audio."
              />
            )}
          </div>
        </motion.section>
      </div>
    </div>
  )
}
