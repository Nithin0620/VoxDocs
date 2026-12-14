import React, { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  deleteDocument,
  downloadDocumentFile,
  getAllDocuments,
  getDocument,
  reindexDocument,
} from '../api'
import { useAuth } from '../context/AuthContext'
import Loading from '../components/Loading'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'
import DocumentCard from '../components/DocumentCard'

const PAGE_SIZE = 6

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function DocumentsPage() {
  const { pushToast } = useAuth()
  const [documents, setDocuments] = useState([])
  const [selected, setSelected] = useState(null)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [detailLoading, setDetailLoading] = useState(false)
  const [error, setError] = useState(null)
  const [busyId, setBusyId] = useState(null)
  const [previewLoading, setPreviewLoading] = useState(false)

  useEffect(() => {
    async function load() {
      setLoading(true)
      try {
        const docs = await getAllDocuments()
        setDocuments(Array.isArray(docs) ? docs : [])
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase()
    if (!term) return documents
    return documents.filter(doc => (doc.filename || '').toLowerCase().includes(term))
  }, [documents, search])

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const safePage = Math.min(page, totalPages)
  const paged = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE)

  useEffect(() => {
    if (page > totalPages) setPage(totalPages)
  }, [page, totalPages])

  async function openDocument(id) {
    setDetailLoading(true)
    setError(null)
    try {
      const doc = await getDocument(id)
      setSelected(doc)
    } catch (err) {
      setError(err.message)
    } finally {
      setDetailLoading(false)
    }
  }

  async function handleDelete(id) {
    if (!window.confirm('Delete this document, its vectors, and the stored PDF?')) return
    setBusyId(id)
    setError(null)
    try {
      await deleteDocument(id)
      setDocuments(previous => previous.filter(doc => doc.id !== id))
      if (selected?.id === id) setSelected(null)
      pushToast({ type: 'success', title: 'Document deleted', message: 'Vectors and the stored PDF were removed.' })
    } catch (err) {
      setError(err.message)
      pushToast({ type: 'error', title: 'Delete failed', message: err.message })
    } finally {
      setBusyId(null)
    }
  }

  async function handleReindex(id) {
    setBusyId(id)
    setError(null)
    try {
      const updated = await reindexDocument(id)
      setDocuments(previous => previous.map(doc => (doc.id === id ? updated : doc)))
      if (selected?.id === id) setSelected(updated)
      pushToast({ type: 'success', title: 'Re-indexed', message: `${updated.filename} was re-chunked and embedded.` })
    } catch (err) {
      setError(err.message)
      pushToast({ type: 'error', title: 'Re-index failed', message: err.message })
    } finally {
      setBusyId(null)
    }
  }

  async function handlePreview() {
    if (!selected) return
    setPreviewLoading(true)
    try {
      const url = await downloadDocumentFile(selected.id)
      const link = document.createElement('a')
      link.href = url
      link.target = '_blank'
      link.rel = 'noopener noreferrer'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.setTimeout(() => URL.revokeObjectURL(url), 60_000)
    } catch (err) {
      pushToast({ type: 'error', title: 'Preview failed', message: err.message })
    } finally {
      setPreviewLoading(false)
    }
  }

  if (loading) return <Loading message="Loading document library..." />

  const rangeStart = filtered.length ? (safePage - 1) * PAGE_SIZE + 1 : 0
  const rangeEnd = Math.min(safePage * PAGE_SIZE, filtered.length)

  return (
    <div className="space-y-4">
      {error && <ErrorMessage error={error} />}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left list */}
        <div className="space-y-4 lg:col-span-5">
          <div className="glass-panel p-4">
            <div className="flex items-center justify-between gap-2">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#0F9D7A]">
                  Library
                </span>
                <h2 className="text-lg font-bold text-[#0D1F1A]">
                  Indexed Documents ({documents.length})
                </h2>
              </div>
              <Link
                to="/upload"
                className="rounded-full bg-[#0D1F1A] px-3.5 py-1.5 text-xs font-bold text-white transition hover:bg-[#0F9D7A]"
              >
                + Upload
              </Link>
            </div>

            <label className="mt-3 block">
              <span className="sr-only">Filter documents by filename</span>
              <input
                type="search"
                value={search}
                onChange={e => {
                  setSearch(e.target.value)
                  setPage(1)
                }}
                placeholder="Filter by filename..."
                className="w-full rounded-xl border border-[#0D1F1A]/12 bg-white px-3.5 py-2 text-sm text-[#0D1F1A] outline-none placeholder:text-[#0D1F1A]/40 focus:border-[#0F9D7A]"
              />
            </label>
          </div>

          {paged.length === 0 ? (
            <EmptyState
              title="No documents found"
              description={
                documents.length === 0
                  ? 'Upload your first PDF to populate your semantic library.'
                  : 'No documents match your search filter.'
              }
            />
          ) : (
            <div className="space-y-2.5">
              {paged.map(doc => (
                <DocumentCard
                  key={doc.id}
                  doc={doc}
                  isSelected={selected?.id === doc.id}
                  busy={busyId === doc.id}
                  onOpen={openDocument}
                  onDelete={handleDelete}
                  onReindex={handleReindex}
                />
              ))}
            </div>
          )}

          <div className="flex items-center justify-between gap-2 text-xs font-semibold text-[#0D1F1A]/55">
            <span>
              {filtered.length ? `Showing ${rangeStart}–${rangeEnd} of ${filtered.length}` : 'No results'}
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setPage(previous => Math.max(1, previous - 1))}
                disabled={safePage <= 1}
                className="rounded-full border border-[#0D1F1A]/12 bg-white px-3 py-1.5 font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A] disabled:opacity-40"
              >
                Prev
              </button>
              <span className="text-[#0D1F1A]/45">
                {safePage} / {totalPages}
              </span>
              <button
                type="button"
                onClick={() => setPage(previous => Math.min(totalPages, previous + 1))}
                disabled={safePage >= totalPages}
                className="rounded-full border border-[#0D1F1A]/12 bg-white px-3 py-1.5 font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A] disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
        </div>

        {/* Right detail panel */}
        <div className="lg:col-span-7">
          {detailLoading ? (
            <Loading message="Inspecting document metadata..." />
          ) : selected ? (
            <motion.div
              key={selected.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-6 sm:p-8"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="min-w-0">
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-[#0F9D7A]/30 bg-[#0F9D7A]/10 px-3 py-0.5 text-[11px] font-bold uppercase tracking-wider text-[#0F9D7A]">
                    <span className="h-1.5 w-1.5 rounded-full bg-[#0F9D7A]" />
                    {selected.status === 'success' ? 'Vector Synced' : selected.status || 'Indexed'}
                  </span>
                  <h3 className="mt-3 truncate text-2xl font-bold tracking-tight text-[#0D1F1A]">
                    {selected.filename}
                  </h3>
                  <div className="mt-1 text-xs text-[#0D1F1A]/55">
                    Uploaded {selected.uploaded_at ? new Date(selected.uploaded_at).toLocaleString() : 'recently'}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={handlePreview}
                  disabled={previewLoading}
                  className="shrink-0 rounded-full border border-[#0D1F1A]/12 bg-white px-4 py-2 text-xs font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A] disabled:opacity-50"
                >
                  {previewLoading ? 'Opening…' : 'Open PDF'}
                </button>
              </div>

              <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="rounded-2xl border border-[#0D1F1A]/10 bg-[#0D1F1A]/[0.02] p-4">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#0D1F1A]/55">
                    Chunks
                  </div>
                  <div className="mt-1 text-2xl font-bold text-[#0D1F1A]">
                    {selected.chunk_count ?? 0}
                  </div>
                </div>
                <div className="rounded-2xl border border-[#0F9D7A]/25 bg-[#0F9D7A]/[0.05] p-4">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#0F9D7A]">
                    Embeddings
                  </div>
                  <div className="mt-1 text-2xl font-bold text-[#0D1F1A]">
                    {selected.embedding_count ?? 0}
                  </div>
                </div>
                <div className="rounded-2xl border border-[#0D1F1A]/10 bg-[#0D1F1A]/[0.02] p-4">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#0D1F1A]/55">
                    File Size
                  </div>
                  <div className="mt-1 text-2xl font-bold text-[#0D1F1A]">
                    {formatBytes(selected.file_size)}
                  </div>
                </div>
              </div>

              {selected.file_path && (
                <div className="mt-5 rounded-2xl border border-[#0D1F1A]/10 bg-white/80 p-4">
                  <div className="text-[11px] font-bold uppercase tracking-wider text-[#0D1F1A]/50">
                    Storage Path
                  </div>
                  <div className="mt-1 break-all font-mono text-xs text-[#0D1F1A]/75">
                    {selected.file_path}
                  </div>
                </div>
              )}

              <div className="mt-6 flex flex-wrap gap-3">
                <Link
                  to="/ask"
                  className="rounded-full bg-[#0D1F1A] px-6 py-2.5 text-xs font-bold text-white transition hover:bg-[#0F9D7A]"
                >
                  Chat about documents →
                </Link>
                <Link
                  to="/voice"
                  className="rounded-full border border-[#0D1F1A]/15 bg-white px-6 py-2.5 text-xs font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A]"
                >
                  Open Voice Studio
                </Link>
                <button
                  type="button"
                  onClick={() => handleReindex(selected.id)}
                  disabled={busyId === selected.id}
                  className="rounded-full border border-[#0D1F1A]/15 bg-white px-6 py-2.5 text-xs font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A] disabled:opacity-50"
                >
                  {busyId === selected.id ? 'Re-indexing…' : 'Re-index'}
                </button>
                <button
                  type="button"
                  onClick={() => handleDelete(selected.id)}
                  disabled={busyId === selected.id}
                  className="rounded-full border border-rose-500/25 bg-rose-50/80 px-6 py-2.5 text-xs font-bold text-rose-700 transition hover:bg-rose-100 disabled:opacity-50"
                >
                  Delete
                </button>
              </div>
            </motion.div>
          ) : (
            <EmptyState
              title="Select a document"
              description="Choose any indexed PDF from the left to inspect its chunk count, embeddings, preview it, or re-index it."
            />
          )}
        </div>
      </div>
    </div>
  )
}
