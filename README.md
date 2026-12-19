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
- **Chat-first workspace** — conversation rail, auto-created sessions, citations, copy, and per-answer playback.
- **Speech-to-text** — record in-browser (MediaRecorder) or upload audio; Whisper auto-detects language.
- **Text-to-speech** — synthesize answers with ElevenLabs (multilingual v2, cached per user).
- **Hands-free voice loop** — one action records, transcribes, asks your documents, and speaks the answer.
- **Authentication** — email/password (bcrypt) and Google OAuth with short-lived access JWTs + rotating refresh cookies.
- **Document library** — search, paginate, preview PDFs, re-index, and delete documents.
- **Themes** — persistent light/dark toggle with system preference detection.
- **Modern UI** — React + Vite + Tailwind, protected routes, toasts.

## Tech stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI, Pydantic, Uvicorn (Python 3.10+) |
| Database | MongoDB Atlas via Beanie + Motor (async ODM) |
| AI / RAG | Groq `openai/gpt-oss-120b` (LLM), OpenAI `text-embedding-3-small`, Qdrant vector store (FAISS-style local fallback) |
| Voice | OpenAI Whisper (STT), ElevenLabs multilingual v2 (TTS) |
| Auth | JWT (python-jose), bcrypt, refresh-token rotation, Google OAuth |
| Frontend | React 18, React Router, Axios, TailwindCSS, Vite |
| Infra | Docker, docker-compose |

> P0–P5 (done): Groq LLM, async RAG/voice clients, Qdrant per-user filtering,
> strict tenant isolation, refresh-token auth + revocation/reset, rate limits and
> usage caps, per-user audio with ffmpeg normalization and TTS caching, a
> chat-first UI with sanitized markdown + answer playback, multi-file upload,
> document preview/re-index, light/dark themes, and accessibility passes.
> P6 (done): backend/frontend tests, 70% backend coverage gate, Playwright
> golden path, GitHub Actions CI, lint/type gates, structured logs, `/metrics`,
> optional Sentry, and a k6 load script. Next (see `plan.md`): P7 deployment.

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
./start.sh
```

`start.sh` loads `backend/.env`, uses `backend/venv` when present, enables reload
in development, and disables reload/uses workers when `APP_ENV=production`.
Override it with `HOST`, `PORT`/`APP_PORT`, `LOG_LEVEL`, `RELOAD`, `WORKERS`, or
`PYTHON_BIN` as needed.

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
| `JWT_SECRET_KEY`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | Auth tokens (required secret outside dev) |
| `RESEND_API_KEY`, `EMAIL_FROM`, `PASSWORD_RESET_URL` | Password reset email |
| `AUTH_COOKIE_SECURE`, `AUTH_COOKIE_SAMESITE`, `AUTH_COOKIE_DOMAIN` | Cookie policy |
| `RATE_LIMIT_ENABLED`, `AUTH_RATE_LIMIT_PER_MINUTE`, `USER_RATE_LIMIT_PER_MINUTE` | Request throttling |
| `DAILY_CHAT_REQUESTS`, `MONTHLY_TOKENS`, `DAILY_UPLOADS`, `MAX_STORAGE_BYTES`, `MONTHLY_TTS_CHARS` | Per-user usage caps |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` | Google OAuth |
| `FRONTEND_URL`, `ALLOWED_ORIGINS` | CORS / redirects |
| `MAX_UPLOAD_SIZE`, `CHUNK_SIZE_TOKENS`, `CHUNK_OVERLAP_TOKENS`, `MAX_CONTEXT_TOKENS` | Document processing + prompt budget |
| `STT_MAX_SIZE_BYTES`, `STT_MAX_DURATION_SECONDS`, `STT_LANGUAGE` | Whisper limits + optional language override |
| `TTS_TIMEOUT_SECONDS`, `TTS_CACHE_ENABLED`, `AUDIO_STORAGE_DIR` | TTS robustness + per-user audio storage |
| `APP_ENV`, `STRICT_STARTUP` | Runtime behavior (fail fast in prod) |
| `LOG_LEVEL`, `LOG_FORMAT` | Structured logging level and `json`/`text` format |
| `METRICS_ENABLED` | Expose Prometheus metrics at `/metrics` |
| `SENTRY_DSN`, `SENTRY_ENVIRONMENT`, `SENTRY_RELEASE`, `SENTRY_TRACES_SAMPLE_RATE` | Optional Sentry error tracking and tracing |

Frontend uses `VITE_API_URL` (defaults to `http://localhost:8000`).

### Data migration (pre-tenancy rows)

If you have sessions/messages/documents created before per-user ownership, run
the idempotent backfill once (from `backend/`):

```bash
python scripts/backfill_user_id.py --owner-email you@example.com --dry-run
python scripts/backfill_user_id.py --owner-email you@example.com
```

## API overview (prefix `/api/v1`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/signup`, `/auth/login` | Email/password auth (sets access + refresh cookies) |
| POST | `/auth/refresh` | Rotate refresh token and issue a new access token |
| POST | `/auth/forgot-password` | Send a single-use reset link (Resend) |
| POST | `/auth/reset-password` | Consume a reset token and set a new password |
| GET | `/auth/google`, `/auth/google/callback` | Google OAuth flow |
| GET | `/auth/me` | Current user |
| POST | `/auth/logout` | Revoke access + refresh tokens and clear cookies |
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
| GET | `/documents/{doc_id}/file` | Authenticated PDF preview/download |
| POST | `/documents/{doc_id}/reindex` | Re-chunk and re-embed a stored PDF |
| DELETE | `/documents/{doc_id}` | Delete a document, its vectors, and file |
| GET | `/documents/stats/overview` | Per-user document statistics |

Full details in `backend/docs/API_ENDPOINTS.md` and `backend/docs/API_REFERENCE.md`.

## Testing and quality gates

```bash
cd backend
venv/bin/python -m pytest -q
venv/bin/flake8 app tests
venv/bin/mypy app

cd ../frontend
npm run lint
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

CI repeats these checks on every PR and enforces the 70% backend coverage gate.
For a load test against a running instance:

```bash
cd backend
USER_EMAIL=you@example.com USER_PASSWORD='your-password' \
BASE_URL=http://localhost:8000 k6 run load_test.js
```

The script ramps `/ask` and `/upload` traffic and fails on high error rates or
p95 latency above 3s/10s.

## Observability

- `/health` is a liveness probe; `/ready` verifies MongoDB and vector-store access.
- `/metrics` exposes Prometheus counters and histograms when `METRICS_ENABLED=true`.
- Responses and structured JSON logs share an `X-Request-ID` correlation ID.
- OpenAI embeddings/Whisper, Groq LLM, and ElevenLabs TTS calls emit duration and
  failure metrics.
- Set `SENTRY_DSN` to enable Sentry error tracking; `SENTRY_ENVIRONMENT`,
  `SENTRY_RELEASE`, and `SENTRY_TRACES_SAMPLE_RATE` tune reporting.

## Security notes

- Never commit `.env` or API keys. Outside development the app refuses to start with the default/weak `JWT_SECRET_KEY` or a wildcard CORS origin.
- Serve over HTTPS with `AUTH_COOKIE_SECURE=true` (default when `APP_ENV=production`); access tokens live 15 minutes and are renewed via rotating httpOnly refresh cookies.
- Logout and password resets revoke refresh tokens; access-token `jti`s are denylisted until expiry.
- State-changing cookie-auth requests are protected by Origin checks; tune `ALLOWED_ORIGINS` to your exact frontend origins.
- Auth endpoints are rate-limited per IP and business endpoints per IP/user (in-memory; use gateway limits for multi-instance deployments).
- Usage caps: daily chats/uploads, monthly tokens/TTS characters, and total storage per user (HTTP 429 when exceeded).
- Uploads must pass PDF/audio magic-byte checks, are size-limited, stored outside the web root with randomized names.
- Responses include HSTS (HTTPS), `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and an API CSP; request IDs are attached for structured logging.
- Sessions, messages, documents, and vector search are scoped per user; cross-tenant lookups return a uniform 404.
- CI runs `pip-audit` and `npm audit` via `.github/workflows/security.yml`.
- PDF-bomb/virus scanning, global provider budget guards, durable object storage, and account-deletion cascades remain tracked in `plan.md`.

## License

[MIT](./LICENSE)
