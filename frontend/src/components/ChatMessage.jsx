import React, { useEffect, useRef, useState } from 'react'
import { downloadAudio, textToSpeech } from '../api'
import { useAuth } from '../context/AuthContext'
import Markdown from './Markdown'

function formatTime(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleString()
}

export default function ChatMessage({ message, index = 0 }) {
  const { pushToast } = useAuth()
  const [synthesizing, setSynthesizing] = useState(false)
  const [audioUrl, setAudioUrl] = useState(null)
  const audioRef = useRef(null)

  useEffect(
    () => () => {
      if (audioUrl) URL.revokeObjectURL(audioUrl)
    },
    [audioUrl],
  )

  async function handleCopy() {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(message.answer)
      } else {
        const area = document.createElement('textarea')
        area.value = message.answer
        area.setAttribute('readonly', '')
        area.style.position = 'fixed'
        area.style.opacity = '0'
        document.body.appendChild(area)
        area.select()
        document.execCommand('copy')
        document.body.removeChild(area)
      }
      pushToast({ type: 'success', title: 'Copied', message: 'Answer copied to clipboard.' })
    } catch {
      pushToast({ type: 'error', title: 'Copy failed', message: 'Could not access the clipboard.' })
    }
  }

  async function handlePlay() {
    if (audioUrl) {
      audioRef.current?.play()
      return
    }
    setSynthesizing(true)
    try {
      const result = await textToSpeech(message.answer)
      const url = await downloadAudio(result.filename)
      setAudioUrl(previous => {
        if (previous) URL.revokeObjectURL(previous)
        return url
      })
    } catch (err) {
      pushToast({ type: 'error', title: 'Audio unavailable', message: err.message })
    } finally {
      setSynthesizing(false)
    }
  }

  const confidence =
    message.confidence !== undefined && message.confidence !== null
      ? Math.round(Number(message.confidence) * 100)
      : null

  return (
    <article aria-label={`Conversation turn ${index + 1}`} className="space-y-2.5">
      <div className="flex justify-end">
        <div className="max-w-[85%] rounded-2xl rounded-br-md bg-[#0D1F1A] px-4 py-3 text-sm leading-relaxed text-white shadow-[0_10px_24px_rgba(13,31,26,0.12)]">
          {message.question}
        </div>
      </div>

      <div className="flex justify-start">
        <div className="w-full max-w-[95%] rounded-2xl rounded-bl-md border border-[#0D1F1A]/10 bg-white/85 p-4 shadow-[0_12px_32px_rgba(13,31,26,0.05)] backdrop-blur-xl">
          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-semibold text-[#0D1F1A]/45">
            <span>{formatTime(message.created_at)}</span>
            {confidence !== null && (
              <span className="rounded-full border border-[#0F9D7A]/30 bg-[#0F9D7A]/10 px-2.5 py-0.5 font-bold text-[#0F9D7A]">
                Confidence {confidence}%
              </span>
            )}
          </div>

          <Markdown text={message.answer} className="mt-2 text-[#0D1F1A]/90" />

          {Array.isArray(message.sources) && message.sources.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-1.5 border-t border-[#0D1F1A]/8 pt-3">
              {message.sources.map((source, sourceIndex) => (
                <span
                  key={`${source}-${sourceIndex}`}
                  className="rounded-full border border-[#0F9D7A]/25 bg-[#0F9D7A]/[0.06] px-2.5 py-0.5 text-[11px] font-semibold text-[#0F9D7A]"
                >
                  {source}
                </span>
              ))}
            </div>
          )}

          <div className="mt-3 flex items-center gap-2">
            <button
              type="button"
              onClick={handleCopy}
              className="rounded-full border border-[#0D1F1A]/12 bg-white px-3 py-1.5 text-[11px] font-bold text-[#0D1F1A]/75 transition hover:border-[#0F9D7A] hover:text-[#0F9D7A]"
            >
              Copy
            </button>
            <button
              type="button"
              onClick={handlePlay}
              disabled={synthesizing}
              aria-label="Play answer aloud"
              className="inline-flex items-center gap-1.5 rounded-full border border-[#0D1F1A]/12 bg-white px-3 py-1.5 text-[11px] font-bold text-[#0D1F1A]/75 transition hover:border-[#0F9D7A] hover:text-[#0F9D7A] disabled:opacity-50"
            >
              <span className="h-1.5 w-1.5 rounded-full bg-[#0F9D7A]" />
              {synthesizing ? 'Synthesizing…' : 'Play'}
            </button>
          </div>

          {audioUrl && (
            <audio
              ref={audioRef}
              src={audioUrl}
              controls
              autoPlay
              aria-label="Answer audio"
              className="mt-3 w-full"
            />
          )}
        </div>
      </div>
    </article>
  )
}
