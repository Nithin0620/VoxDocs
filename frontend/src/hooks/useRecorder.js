import { useCallback, useEffect, useRef, useState } from 'react'

const MIME_CANDIDATES = [
  'audio/webm;codecs=opus',
  'audio/webm',
  'audio/ogg;codecs=opus',
  'audio/ogg',
  'audio/mp4',
]

function pickMimeType() {
  if (typeof window === 'undefined' || !window.MediaRecorder) return ''
  return MIME_CANDIDATES.find(type => window.MediaRecorder.isTypeSupported(type)) || ''
}

function extensionFor(type = '') {
  if (type.includes('ogg')) return 'ogg'
  if (type.includes('mp4') || type.includes('m4a')) return 'm4a'
  return 'webm'
}

/**
 * Browser microphone recorder with a live level meter.
 * Returns `{ recording, level, elapsed, error, start, stop, cancel, reset }`.
 */
export function useRecorder() {
  const [recording, setRecording] = useState(false)
  const [level, setLevel] = useState(0)
  const [elapsed, setElapsed] = useState(0)
  const [error, setError] = useState(null)

  const recorderRef = useRef(null)
  const streamRef = useRef(null)
  const chunksRef = useRef([])
  const audioContextRef = useRef(null)
  const frameRef = useRef(null)
  const timerRef = useRef(null)
  const startedAtRef = useRef(0)
  const cancelledRef = useRef(false)

  const releaseResources = useCallback(() => {
    if (frameRef.current) cancelAnimationFrame(frameRef.current)
    frameRef.current = null
    if (timerRef.current) clearInterval(timerRef.current)
    timerRef.current = null
    if (audioContextRef.current) {
      audioContextRef.current.close().catch(() => {})
    }
    audioContextRef.current = null
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop())
    }
    streamRef.current = null
    recorderRef.current = null
  }, [])

  useEffect(() => releaseResources, [releaseResources])

  const start = useCallback(async () => {
    setError(null)
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setError('Audio recording is not supported in this browser.')
      return false
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream
      const mimeType = pickMimeType()
      const recorder = new window.MediaRecorder(
        stream,
        mimeType ? { mimeType } : undefined,
      )
      chunksRef.current = []
      cancelledRef.current = false
      recorder.ondataavailable = event => {
        if (event.data && event.data.size > 0) chunksRef.current.push(event.data)
      }
      recorder.start(250)
      recorderRef.current = recorder
      startedAtRef.current = Date.now()
      setRecording(true)
      setElapsed(0)
      timerRef.current = setInterval(() => {
        setElapsed(Math.floor((Date.now() - startedAtRef.current) / 1000))
      }, 250)

      const AudioContext = window.AudioContext || window.webkitAudioContext
      if (AudioContext) {
        const context = new AudioContext()
        audioContextRef.current = context
        const analyser = context.createAnalyser()
        analyser.fftSize = 256
        context.createMediaStreamSource(stream).connect(analyser)
        const samples = new Uint8Array(analyser.frequencyBinCount)
        const tick = () => {
          analyser.getByteTimeDomainData(samples)
          let sum = 0
          for (let i = 0; i < samples.length; i += 1) {
            const value = (samples[i] - 128) / 128
            sum += value * value
          }
          setLevel(Math.min(1, Math.sqrt(sum / samples.length) * 3))
          frameRef.current = requestAnimationFrame(tick)
        }
        tick()
      }
      return true
    } catch (err) {
      releaseResources()
      setRecording(false)
      if (err?.name === 'NotAllowedError' || err?.name === 'SecurityError') {
        setError('Microphone permission was denied. Allow access and try again.')
      } else if (err?.name === 'NotFoundError') {
        setError('No microphone was found on this device.')
      } else {
        setError(err?.message || 'Could not start recording.')
      }
      return false
    }
  }, [releaseResources])

  const stop = useCallback(
    () =>
      new Promise(resolve => {
        const recorder = recorderRef.current
        if (!recorder || recorder.state === 'inactive') {
          releaseResources()
          setRecording(false)
          resolve(null)
          return
        }
        recorder.onstop = () => {
          const wasCancelled = cancelledRef.current
          const type = recorder.mimeType || 'audio/webm'
          const chunks = chunksRef.current
          releaseResources()
          setRecording(false)
          setLevel(0)
          if (wasCancelled) {
            resolve(null)
            return
          }
          const blob = new Blob(chunks, { type })
          if (!blob.size) {
            resolve(null)
            return
          }
          const extension = extensionFor(type)
          resolve(
            new File([blob], `voice-${Date.now()}.${extension}`, { type }),
          )
        }
        recorder.stop()
      }),
    [releaseResources],
  )

  const cancel = useCallback(() => {
    cancelledRef.current = true
    const recorder = recorderRef.current
    if (recorder && recorder.state !== 'inactive') {
      recorder.onstop = null
      recorder.stop()
    }
    releaseResources()
    setRecording(false)
    setLevel(0)
    setElapsed(0)
  }, [releaseResources])

  const reset = useCallback(() => {
    setError(null)
    setElapsed(0)
    setLevel(0)
  }, [])

  return { recording, level, elapsed, error, start, stop, cancel, reset }
}
