# VoxDocs — AI-Powered Voice Document Assistant

Upload PDF documents and ask questions about them — by text or voice — and get
answers spoken back to you. VoxDocs combines **Retrieval-Augmented Generation
(RAG)** with **speech-to-text** and **text-to-speech** in a clean full-stack
web app.

> Status: active development. See [`plan.md`](./plan.md) for the multi-phase
> remediation and productionization roadmap.

## Features

- **PDF upload & processing** — extract text, chunk with overlap, embed.
- **RAG Q&A** — retrieve relevant chunks (vector search) and answer with an LLM.
- **Chat sessions** — persist conversations and per-question sources/confidence.
- **Speech-to-text** — transcribe audio with OpenAI Whisper.
- **Text-to-speech** — synthesize answers with ElevenLabs.
- **Authentication** — email/password (bcrypt + JWT cookie) and Google OAuth.
- **Document library** — list documents with chunk/embedding statistics.
- **Modern UI** — React + Vite + Tailwind, protected routes, toasts.

## Tech stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI, Pydantic, Uvicorn (Python 3.10+) |
| Database | MongoDB Atlas via Beanie + Motor (async ODM) |
| AI / RAG | Groq `openai/gpt-oss-120b` (LLM), OpenAI `text-embedding-3-small`, Qdrant vector store (FAISS-style local fallback) |
| Voice | OpenAI Whisper (STT), ElevenLabs multilingual v2 (TTS) |
| Auth | JWT (python-jose), bcrypt, Google OAuth |
| Frontend | React 18, React Router, Axios, TailwindCSS, Vite |
| Infra | Docker, docker-compose |

> P1 (done): Groq LLM, async/non-blocking RAG + voice calls, Qdrant-backed
> vector store with per-user payload filtering, idempotent re-indexing, document
> deletion, token-aware chunking, prompt hardening, and clean upstream 502/503
> error mapping. Next (see `plan.md`): strict multi-tenancy across sessions and
> documents, refresh-token auth, object storage, and AWS/GCP deployment.

## Repository layout

```
VoxDocs/
├── backend/            FastAPI application
│   ├── app/
│   │   ├── main.py          App entry, middleware, router wiring
│   │   ├── config.py        Environment & settings
│   │   ├── db/              Mongo connection + Beanie models
│   │   ├── routes/          auth, upload, query, voice, session, documents
│   │   ├── services/        auth, rag, chat, document, voice
│   │   ├── utils/           embeddings/FAISS, file loader, filename safety
│   │   └── models/          Request/response schemas
│   ├── requirements.txt
│   ├── Dockerfile
│   └── docker-compose.yml
├── frontend/           React SPA (Vite + Tailwind)
│   └── src/                 pages, components, context, api client
├── plan.md             Remediation & productionization plan
└── README.md
```

## Quick start

### Prerequisites

- Python 3.10+
- Node.js 18+
- MongoDB Atlas connection string
- API keys: OpenAI, ElevenLabs; optional Google OAuth client

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                # then fill in your keys
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- Health: http://localhost:8000/health

### 2. Frontend

```bash
cd frontend
npm install
echo "VITE_API_URL=http://localhost:8000" > .env
npm run dev                         # http://localhost:3000
```

### 3. Docker (backend + MongoDB + Qdrant)

```bash
cd backend
cp .env.example .env                # add OPENAI_API_KEY, GROQ_API_KEY, ELEVENLABS_API_KEY
docker compose up --build           # API on http://localhost:8000
```

The compose stack runs the API, MongoDB, and Qdrant and sets
`VECTOR_STORE=qdrant` automatically.

## Configuration

All backend settings live in `backend/.env` (see `backend/.env.example`). Key
variables:

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | Embeddings + Whisper STT |
| `GROQ_API_KEY`, `GROQ_BASE_URL`, `GROQ_MODEL` | LLM answer generation (default `openai/gpt-oss-120b`) |
| `ELEVENLABS_API_KEY`, `ELEVENLABS_MODEL` | Text-to-speech |
| `MONGODB_URI`, `DATABASE_NAME` | MongoDB Atlas connection |
| `VECTOR_STORE`, `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_COLLECTION` | Vector store (`qdrant` prod, `faiss` dev) |
| `JWT_SECRET_KEY`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Auth tokens |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` | Google OAuth |
| `FRONTEND_URL`, `ALLOWED_ORIGINS` | CORS / redirects |
| `MAX_UPLOAD_SIZE`, `CHUNK_SIZE_TOKENS`, `CHUNK_OVERLAP_TOKENS`, `MAX_CONTEXT_TOKENS` | Document processing + prompt budget |
| `APP_ENV`, `STRICT_STARTUP` | Runtime behavior (fail fast in prod) |

Frontend uses `VITE_API_URL` (defaults to `http://localhost:8000`).

## API overview (prefix `/api/v1`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/signup`, `/auth/login` | Email/password auth (JWT cookie) |
| GET | `/auth/google`, `/auth/google/callback` | Google OAuth flow |
| GET | `/auth/me` | Current user |
| POST | `/auth/logout` | Clear session |
| POST | `/upload/` | Upload & process a PDF |
| GET | `/upload/status` | RAG + document statistics |
| POST | `/ask/` | Ask a question (legacy, no history) |
| POST | `/ask/session` | Ask within a chat session |
| POST | `/voice/speech-to-text` | Transcribe audio |
| POST | `/voice/text-to-speech` | Synthesize speech |
| GET | `/voice/audio/{filename}` | Download generated audio |
| GET/POST/DELETE | `/session...` | Manage chat sessions |
| GET | `/documents` | List the current user's documents |
| GET | `/documents/{doc_id}` | Inspect one document |
| DELETE | `/documents/{doc_id}` | Delete a document, its vectors, and file |
| GET | `/documents/stats/overview` | Per-user document statistics |

Full details in `backend/API_ENDPOINTS.md` and `backend/API_REFERENCE.md`.

## Security notes

- Never commit `.env` or API keys.
- Set `STRICT_STARTUP=true` and a strong `JWT_SECRET_KEY` in production.
- Serve over HTTPS with `AUTH_COOKIE_SECURE=true`.
- PDFs, chunks, and audio are stored on the server — review `plan.md` (P2/P3)
  for the multi-tenancy and hardening work still in progress.

## License

[MIT](./LICENSE)
