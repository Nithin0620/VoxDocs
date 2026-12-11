import React, { useState } from 'react'
import { motion } from 'framer-motion'
import { speechToText, textToSpeech, downloadAudio } from '../api'
import Loading from '../components/Loading'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'

const STUDIO_BARS = [28, 62, 40, 88, 52, 96, 44, 78, 36, 84, 56, 42, 70, 32]

export default function VoicePage() {
  const [audioFile, setAudioFile] = useState(null)
  const [transcript, setTranscript] = useState(null)
  const [ttsText, setTtsText] = useState('')
  const [ttsResult, setTtsResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  function handleAudioChange(e) {
    setAudioFile(e.target.files?.[0] || null)
    setTranscript(null)
    setError(null)
  }

  async function handleTranscribe(e) {
    e.preventDefault()
    if (!audioFile) return setError('Please select an audio file.')
    setLoading(true)
    setError(null)
    try {
      const resp = await speechToText(audioFile)
      setTranscript(resp)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleTts(e) {
    e.preventDefault()
    if (!ttsText.trim()) return setError('Enter text to synthesize.')
    setLoading(true)
    setError(null)
    setTtsResult(null)
    try {
      const resp = await textToSpeech(ttsText)
      setTtsResult(resp)
      if (resp.audio_url) {
        const segments = resp.audio_url.split('/')
        const filename = segments[segments.length - 1]
        const url = await downloadAudio(filename)
        setTtsResult(prev => ({ ...prev, audio_blob_url: url }))
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      {loading && <Loading message="Processing acoustic stream..." />}
      {error && <ErrorMessage error={error} />}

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
                  {audioFile ? audioFile.name : 'Select an audio file (MP3, WAV, M4A, WebM)'}
                </div>
                <div className="mt-1 text-xs text-[#0D1F1A]/55">
                  {audioFile
                    ? `${(audioFile.size / 1024).toFixed(1)} KB ready`
                    : 'Click to browse audio recording'}
                </div>
              </label>

              <button
                type="submit"
                disabled={loading || !audioFile}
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
                <button
                  type="button"
                  onClick={() => setTtsText(transcript.text || '')}
                  className="mt-3 rounded-full border border-[#0D1F1A]/15 bg-white px-3.5 py-1 text-[11px] font-bold text-[#0D1F1A] hover:border-[#0F9D7A] hover:text-[#0F9D7A]"
                >
                  Copy to Text-to-Speech →
                </button>
              </div>
            ) : (
              <EmptyState
                title="No transcript yet"
                description="Upload an audio clip to transcribe speech with Whisper."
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

              {/* Animated mini acoustic bars */}
              <div className="flex h-8 items-end gap-1 rounded-xl border border-[#0D1F1A]/10 bg-white px-2.5 py-1.5">
                {STUDIO_BARS.slice(0, 7).map((h, idx) => (
                  <motion.span
                    key={idx}
                    animate={{ height: [`${h * 0.35}%`, `${h}%`, `${h * 0.4}%`] }}
                    transition={{
                      duration: 1.0 + (idx % 3) * 0.2,
                      repeat: Infinity,
                      ease: 'easeInOut',
                      delay: idx * 0.06,
                    }}
                    className={`w-1 rounded-full ${idx % 2 === 0 ? 'bg-[#0F9D7A]' : 'bg-[#0D1F1A]'}`}
                  />
                ))}
              </div>
            </div>

            <form onSubmit={handleTts} className="mt-6 space-y-4">
              <textarea
                value={ttsText}
                onChange={e => setTtsText(e.target.value)}
                rows={5}
                placeholder="Paste a document summary or answer to synthesize studio-grade spoken audio..."
                className="w-full rounded-2xl border border-[#0D1F1A]/12 bg-white/90 p-4 text-sm text-[#0D1F1A] outline-none transition placeholder:text-[#0D1F1A]/35 focus:border-[#0F9D7A] focus:ring-4 focus:ring-[#0F9D7A]/12"
              />
              <button
                type="submit"
                disabled={loading || !ttsText.trim()}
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
                {ttsResult.audio_blob_url && (
                  <audio controls className="mt-3 w-full">
                    <source src={ttsResult.audio_blob_url} />
                  </audio>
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
