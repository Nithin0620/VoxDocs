import React, { useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { getUploadStatus, uploadDocument } from '../api'
import { useAuth } from '../context/AuthContext'
import Loading from '../components/Loading'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'

let itemCounter = 0

function makeItem(file) {
  itemCounter += 1
  return {
    id: `upload-${Date.now()}-${itemCounter}`,
    file,
    name: file.name,
    size: file.size,
    status: 'queued',
    progress: 0,
    error: null,
  }
}

function formatSize(bytes) {
  if (!bytes && bytes !== 0) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

const STATUS_LABEL = {
  queued: 'Queued',
  uploading: 'Uploading',
  success: 'Indexed',
  failed: 'Failed',
}

export default function UploadPage() {
  const { pushToast } = useAuth()
  const [items, setItems] = useState([])
  const [dragActive, setDragActive] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [status, setStatus] = useState(null)
  const inputRef = useRef(null)

  const pendingCount = useMemo(
    () => items.filter(item => item.status === 'queued' || item.status === 'failed').length,
    [items],
  )
  const successCount = items.filter(item => item.status === 'success').length

  function updateItem(id, patch) {
    setItems(previous => previous.map(item => (item.id === id ? { ...item, ...patch } : item)))
  }

  function addFiles(fileList) {
    const incoming = Array.from(fileList || [])
    if (!incoming.length) return

    const pdfs = incoming.filter(
      file => file.type === 'application/pdf' || /\.pdf$/i.test(file.name || ''),
    )
    if (pdfs.length !== incoming.length) {
      pushToast({
        type: 'warning',
        title: 'Some files skipped',
        message: 'Only PDF documents can be uploaded.',
      })
    }
    if (!pdfs.length) {
      setError('Please select one or more PDF files.')
      return
    }

    setError(null)
    setItems(previous => [...previous, ...pdfs.map(makeItem)])
  }

  function handleDrop(event) {
    event.preventDefault()
    event.stopPropagation()
    setDragActive(false)
    if (loading) return
    addFiles(event.dataTransfer?.files)
  }

  function removeItem(id) {
    setItems(previous => previous.filter(item => item.id !== id))
  }

  function clearFinished() {
    setItems(previous => previous.filter(item => item.status !== 'success'))
  }

  async function refreshStatus() {
    try {
      setStatus(await getUploadStatus())
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleUpload(event) {
    event.preventDefault()
    if (loading) return

    const pending = items.filter(item => item.status === 'queued' || item.status === 'failed')
    if (!pending.length) {
      setError('Please add at least one PDF to upload.')
      return
    }

    setLoading(true)
    setError(null)
    let successes = 0
    let failures = 0

    for (const item of pending) {
      updateItem(item.id, { status: 'uploading', progress: 0, error: null })
      try {
        await uploadDocument(item.file, {
          onProgress: progress => updateItem(item.id, { progress }),
        })
        updateItem(item.id, { status: 'success', progress: 100 })
        successes += 1
      } catch (err) {
        updateItem(item.id, { status: 'failed', error: err.message })
        failures += 1
      }
    }

    setLoading(false)
    if (successes) {
      pushToast({
        type: 'success',
        title: 'Upload complete',
        message: `${successes} PDF${successes === 1 ? '' : 's'} chunked and embedded.`,
      })
    }
    if (failures) {
      pushToast({
        type: 'error',
        title: 'Some uploads failed',
        message: `${failures} file${failures === 1 ? '' : 's'} could not be indexed.`,
      })
    }
    await refreshStatus()
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <motion.form
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
        onSubmit={handleUpload}
        className="glass-card p-6 sm:p-8"
      >
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#0F9D7A]">
              Step 01 · Ingestion
            </span>
            <h2 className="mt-1 text-2xl font-bold tracking-tight text-[#0D1F1A]">
              Upload PDF Documents
            </h2>
            <p className="mt-1 text-sm text-[#0D1F1A]/65">
              Add one or more PDFs. VoxDocs extracts clean text, splits overlapping
              token windows, and embeds everything into your private vector namespace.
            </p>
          </div>
          <button
            type="button"
            onClick={refreshStatus}
            disabled={loading}
            className="shrink-0 rounded-full border border-[#0D1F1A]/15 bg-white px-4 py-2 text-xs font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A] disabled:opacity-50"
          >
            Refresh Index Status
          </button>
        </div>

        {/* Drag-and-drop zone */}
        <label
          onDragOver={event => {
            event.preventDefault()
            if (!loading) setDragActive(true)
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          className={`mt-6 flex cursor-pointer flex-col items-center justify-center rounded-[1.75rem] border-2 border-dashed p-8 text-center transition-all ${
            loading ? 'cursor-not-allowed opacity-70' : ''
          } ${
            dragActive
              ? 'border-[#0F9D7A] bg-[#0F9D7A]/[0.06]'
              : 'border-[#0D1F1A]/15 bg-[#0D1F1A]/[0.02] hover:border-[#0F9D7A]/60 hover:bg-[#0F9D7A]/[0.03]'
          }`}
        >
          <input
            ref={inputRef}
            onChange={event => {
              addFiles(event.target.files)
              event.target.value = ''
            }}
            type="file"
            accept="application/pdf"
            multiple
            disabled={loading}
            className="sr-only"
          />
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#0D1F1A] text-white shadow-md">
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M12 16V4m0 0-4 4m4-4 4 4" strokeLinecap="round" strokeLinejoin="round" />
              <path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" strokeLinecap="round" />
            </svg>
          </div>
          <div className="mt-4 text-sm font-bold text-[#0D1F1A]">
            Drop PDFs here, or click to browse
          </div>
          <div className="mt-1 text-xs text-[#0D1F1A]/55">
            Multiple files supported · queued sequentially · up to workspace limits
          </div>
        </label>

        {items.length > 0 && (
          <div className="mt-5 space-y-2.5">
            {items.map(item => (
              <div
                key={item.id}
                className="rounded-2xl border border-[#0D1F1A]/10 bg-white/80 p-3.5"
              >
                <div className="flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <div className="truncate text-sm font-bold text-[#0D1F1A]">{item.name}</div>
                    <div className="mt-0.5 text-[11px] font-semibold uppercase tracking-wider text-[#0D1F1A]/45">
                      {formatSize(item.size)}
                      <span
                        className={`ml-2 ${
                          item.status === 'failed'
                            ? 'text-rose-600'
                            : item.status === 'success'
                              ? 'text-[#0F9D7A]'
                              : 'text-[#0D1F1A]/45'
                        }`}
                      >
                        {STATUS_LABEL[item.status] || item.status}
                      </span>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => removeItem(item.id)}
                    disabled={loading}
                    aria-label={`Remove ${item.name}`}
                    className="rounded-full px-2 py-1 text-sm font-bold text-[#0D1F1A]/40 transition hover:bg-rose-50 hover:text-rose-600 disabled:opacity-40"
                  >
                    ×
                  </button>
                </div>

                {item.status === 'uploading' && (
                  <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[#0D1F1A]/8">
                    <div
                      className="h-full rounded-full bg-[#0F9D7A] transition-[width] duration-200"
                      style={{ width: `${Math.max(4, item.progress)}%` }}
                    />
                  </div>
                )}
                {item.error && (
                  <p className="mt-2 text-xs font-semibold text-rose-600">{item.error}</p>
                )}
              </div>
            ))}
          </div>
        )}

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={loading || !pendingCount}
            className="rounded-full bg-[#0D1F1A] px-7 py-3 text-sm font-semibold text-white shadow-[0_14px_30px_rgba(13,31,26,0.16)] transition hover:-translate-y-0.5 hover:bg-[#0F9D7A] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? 'Processing…' : pendingCount ? `Upload & Index ${pendingCount} PDF${pendingCount === 1 ? '' : 's'}` : 'Upload & Index PDFs'}
          </button>
          {successCount > 0 && (
            <button
              type="button"
              onClick={clearFinished}
              disabled={loading}
              className="rounded-full border border-[#0D1F1A]/15 bg-white px-5 py-3 text-xs font-semibold text-[#0D1F1A]/70 hover:text-[#0D1F1A] disabled:opacity-50"
            >
              Clear finished
            </button>
          )}
        </div>
      </motion.form>

      {loading && <Loading message="Uploading, chunking, and embedding…" />}
      {error && <ErrorMessage error={error} />}

      {successCount > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-[1.75rem] border border-[#0F9D7A]/35 bg-[#0F9D7A]/[0.07] p-6 backdrop-blur-xl"
        >
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
            <div>
              <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
                Indexed Successfully
              </span>
              <div className="mt-1 text-lg font-bold text-[#0D1F1A]">
                {successCount} document{successCount === 1 ? '' : 's'} ready
              </div>
              <div className="mt-1 text-sm text-[#0D1F1A]/70">
                Ask questions across everything you uploaded.
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link
                to="/ask"
                className="shrink-0 rounded-full bg-[#0D1F1A] px-5 py-2.5 text-xs font-bold text-white transition hover:bg-[#0F9D7A]"
              >
                Open Chat →
              </Link>
              <Link
                to="/documents"
                className="shrink-0 rounded-full border border-[#0D1F1A]/15 bg-white px-5 py-2.5 text-xs font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A]"
              >
                View Library
              </Link>
            </div>
          </div>
        </motion.div>
      )}

      {status?.statistics ? (
        <div className="glass-card p-6">
          <div className="text-xs font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
            Vector Store Statistics
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            {Object.entries(status.statistics).map(([key, val]) => (
              <div
                key={key}
                className="rounded-2xl border border-[#0D1F1A]/10 bg-white/80 p-4"
              >
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#0D1F1A]/50">
                  {key.replace(/_/g, ' ')}
                </div>
                <div className="mt-1 text-xl font-bold text-[#0D1F1A]">
                  {typeof val === 'object' ? JSON.stringify(val) : String(val)}
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        <EmptyState
          title="No live index snapshot yet"
          description="Click 'Refresh Index Status' or upload a PDF to inspect vector store statistics."
        />
      )}
    </div>
  )
}
