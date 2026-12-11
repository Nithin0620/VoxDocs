import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { getAllDocuments, getDocument } from '../api'
import Loading from '../components/Loading'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'
import DocumentCard from '../components/DocumentCard'

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function DocumentsPage() {
  const [documents, setDocuments] = useState([])
  const [selected, setSelected] = useState(null)
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [detailLoading, setDetailLoading] = useState(false)
  const [error, setError] = useState(null)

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

  if (loading) return <Loading message="Loading document library..." />
  if (error) return <ErrorMessage error={error} />

  const filtered = documents.filter(d =>
    (d.filename || '').toLowerCase().includes(search.trim().toLowerCase())
  )

  return (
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

          <input
            type="search"
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Filter by filename..."
            className="mt-3 w-full rounded-xl border border-[#0D1F1A]/12 bg-white px-3.5 py-2 text-sm text-[#0D1F1A] outline-none placeholder:text-[#0D1F1A]/40 focus:border-[#0F9D7A]"
          />
        </div>

        {filtered.length === 0 ? (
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
            {filtered.map(d => (
              <DocumentCard
                key={d.id}
                doc={d}
                isSelected={selected?.id === d.id}
                onOpen={openDocument}
              />
            ))}
          </div>
        )}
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
              <div>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-[#0F9D7A]/30 bg-[#0F9D7A]/10 px-3 py-0.5 text-[11px] font-bold uppercase tracking-wider text-[#0F9D7A]">
                  <span className="h-1.5 w-1.5 rounded-full bg-[#0F9D7A]" />
                  Vector Synced
                </span>
                <h3 className="mt-3 text-2xl font-bold tracking-tight text-[#0D1F1A]">
                  {selected.filename}
                </h3>
                <div className="mt-1 text-xs text-[#0D1F1A]/55">
                  Uploaded {selected.uploaded_at ? new Date(selected.uploaded_at).toLocaleString() : 'recently'}
                </div>
              </div>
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
                Query in RAG Q&amp;A →
              </Link>
              <Link
                to="/voice"
                className="rounded-full border border-[#0D1F1A]/15 bg-white px-6 py-2.5 text-xs font-bold text-[#0D1F1A] transition hover:border-[#0F9D7A] hover:text-[#0F9D7A]"
              >
                Open Voice Studio
              </Link>
            </div>
          </motion.div>
        ) : (
          <EmptyState
            title="Select a document"
            description="Choose any indexed PDF from the left to inspect its chunk count, embeddings, and metadata."
          />
        )}
      </div>
    </div>
  )
}
