import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { uploadDocument, getUploadStatus } from '../api'
import Loading from '../components/Loading'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'

export default function UploadPage() {
  const [file, setFile] = useState(null)
  const [dragActive, setDragActive] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)
  const [status, setStatus] = useState(null)

  function handleFileChange(e) {
    const selectedFile = e.target.files?.[0]
    if (selectedFile) {
      setFile(selectedFile)
      setResult(null)
      setError(null)
    }
  }

  function handleDrop(e) {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    const dropped = e.dataTransfer?.files?.[0]
    if (dropped) {
      setFile(dropped)
      setResult(null)
      setError(null)
    }
  }

  async function handleUpload(e) {
    e.preventDefault()
    if (!file) return setError('Please select a PDF file to upload.')

    setLoading(true)
    setError(null)
    try {
      const resp = await uploadDocument(file)
      setResult(resp)
      const st = await getUploadStatus()
      setStatus(st)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleRefreshStatus() {
    setLoading(true)
    setError(null)
    try {
      setStatus(await getUploadStatus())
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
        onSubmit={handleUpload}
        className="glass-card p-6 sm:p-8"
      >
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <span className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#0F9D7A]">
              Step 01 · Ingestion
            </span>
            <h2 className="mt-1 text-2xl font-bold tracking-tight text-[#0D1F1A]">
              Upload PDF Document
            </h2>
            <p className="mt-1 text-sm text-[#0D1F1A]/65">
              VoxDocs extracts clean text, splits into overlapping token windows, and embeds into your vector namespace.
            </p>
          </div>
          <button
            type="button"
            onClick={handleRefreshStatus}
            disabled={loading}
            className="shrink-0 rounded-full border border-[#0D1F1A]/15 bg-white px-4 py-2 text-xs font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A] disabled:opacity-50"
          >
            Refresh Index Status
          </button>
        </div>

        {/* Drag-and-drop zone */}
        <label
          onDragOver={e => {
            e.preventDefault()
            setDragActive(true)
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          className={`mt-6 flex cursor-pointer flex-col items-center justify-center rounded-[1.75rem] border-2 border-dashed p-8 text-center transition-all ${
            dragActive
              ? 'border-[#0F9D7A] bg-[#0F9D7A]/[0.06]'
              : 'border-[#0D1F1A]/15 bg-[#0D1F1A]/[0.02] hover:border-[#0F9D7A]/60 hover:bg-[#0F9D7A]/[0.03]'
          }`}
        >
          <input
            onChange={handleFileChange}
            type="file"
            accept="application/pdf"
            className="sr-only"
          />
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#0D1F1A] text-white shadow-md">
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M12 16V4m0 0-4 4m4-4 4 4" strokeLinecap="round" strokeLinejoin="round" />
              <path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" strokeLinecap="round" />
            </svg>
          </div>
          <div className="mt-4 text-sm font-bold text-[#0D1F1A]">
            {file ? file.name : 'Drop your PDF here, or click to browse'}
          </div>
          <div className="mt-1 text-xs text-[#0D1F1A]/55">
            {file
              ? `${(file.size / 1024).toFixed(1)} KB · Ready to chunk & embed`
              : 'Supports standard PDF documents up to workspace limits'}
          </div>
        </label>

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={loading || !file}
            className="rounded-full bg-[#0D1F1A] px-7 py-3 text-sm font-semibold text-white shadow-[0_14px_30px_rgba(13,31,26,0.16)] transition hover:-translate-y-0.5 hover:bg-[#0F9D7A] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? 'Processing...' : 'Upload & Index PDF'}
          </button>
          {file && (
            <button
              type="button"
              onClick={() => {
                setFile(null)
                setResult(null)
              }}
              className="rounded-full border border-[#0D1F1A]/15 bg-white px-5 py-3 text-xs font-semibold text-[#0D1F1A]/70 hover:text-[#0D1F1A]"
            >
              Clear
            </button>
          )}
        </div>
      </motion.form>

      {loading && <Loading message="Uploading, chunking, and embedding..." />}
      {error && <ErrorMessage error={error} />}

      {result && (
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
              <div className="mt-1 text-lg font-bold text-[#0D1F1A]">{result.filename}</div>
              <div className="mt-1 text-sm text-[#0D1F1A]/70">
                Chunks created: <strong className="text-[#0D1F1A]">{result.chunks_created}</strong>
              </div>
            </div>
            <Link
              to="/ask"
              className="shrink-0 rounded-full bg-[#0D1F1A] px-5 py-2.5 text-xs font-bold text-white transition hover:bg-[#0F9D7A]"
            >
              Ask About This PDF →
            </Link>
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
