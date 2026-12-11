# VoxDocs — Remediation & Productionization Plan

> Status: **v2 — decisions locked** · Owner: _(you)_ · Created: 2026-12-11 · Updated: 2026-12-11
>
> Goal: take VoxDocs from a working single-user demo (~75–80% done) to a
> **secure, multi-tenant, tested, deployable** product (~production-ready).
>
> This document is a living checklist. Tick tasks as they land, keep the
> traceability table (§11) up to date, and never ship a phase with failing
> acceptance criteria.
opencode -s ses_d9ec9f652ffe0agM9NB2HR8PlA
---

## Locked decisions (confirmed by owner)

All previously open questions are now resolved. **These are binding for the
build; revisit only if scale/cost forces it.**

| # | Decision | Choice | Notes / impact |
|---|----------|--------|----------------|
| 1 | Target scope | **Public, multi-user SaaS** | Strict tenant isolation required everywhere |
| 2 | Vector store | **Qdrant** (managed or self-hosted) | Replaces global FAISS; filter by `user_id` payload |
| 3 | Auth tokens | **Access + refresh token + revocation** | Proper logout, rotation, `jti` denylist |
| 4 | Deploy target | **AWS or GCP** (cloud) | Containerized; infra-as-code preferred |
| 5 | Database | **Keep MongoDB Atlas** | Managed, TLS, IP allow-list, backups |
| 6 | LLM provider | **Groq — `openai/gpt-oss-120b`** | OpenAI-compatible API (`https://api.groq.com/openai/v1`); embeddings stay on OpenAI (`text-embedding-3-small`), STT stays Whisper, TTS = ElevenLabs multilingual |
| 7 | Data retention | **Keep PDFs + audio forever** | No auto-purge; requires durable storage + backups + lifecycle policy |
| 8 | Isolation | **Strict isolation** | No admin browsing of user docs; every query scoped by `user_id` |
| 9 | Voice scope | **Multilingual + in-app recording** | Streaming TTS/STT is a bonus, not a gate |
| 10 | Email | **Password reset only, via Resend** | No email verification in v1 |
| 11 | Usage caps | **Yes — per-user caps** | Token/request/storage quotas enforced per account |
| 12 | UI style | **Chat-first single view + optional dark mode** | Consolidate Ask/Sessions; a11y first |
| 13 | CI/quality | **GitHub Actions + coverage gate** | Backend + frontend + E2E + audits |
| 14 | Domain/TLS | **Own domain available** | Configure DNS, TLS, OAuth redirect, CORS |
| 15 | License | **Keep MIT** | No change |

**Provider matrix after decisions:**

- **LLM chat:** Groq `openai/gpt-oss-120b` (OpenAI-compatible endpoint)
- **Embeddings:** OpenAI `text-embedding-3-small` (Groq has no embeddings API)
- **Speech-to-text:** OpenAI `whisper-1`
- **Text-to-speech:** ElevenLabs `eleven_multilingual_v2` (for multilingual)
- **Vector DB:** Qdrant Cloud (recommended) or self-hosted Qdrant container
- **Transactional email:** Resend (password reset only)
- **DB:** MongoDB Atlas · **Deploy:** AWS/GCP · **CI/CD:** GitHub Actions

---

## How to use this plan

- **8 phases** (P0–P7) plus a release gate. Work phases in order except P1/P2,
  which can run in parallel with P6 (UI) if split across people.
- Each phase has: **Goal**, **Tasks**, **Acceptance criteria**, **Effort**,
  and **Files touched**.
- File references are `path:line` against the reviewed commit (`4a431bb`).
- Effort is rough dev-days for one focused developer.
- Definition of Done per task: code + tests + lint/type clean + docs updated.

---

## Phase P0 — Stabilize & Fix Known Bugs (foundation)

**Goal:** Eliminate the confirmed defects that break core behavior or hide
failures, before any refactor. No new features.

**Effort:** 1–2 days

### Tasks
- [x] **Fix audio URL prefix mismatch.** `audio_url` is emitted as
      `/api/v1/audio/...` but the real route is `/api/v1/voice/audio/{filename}`.
      - `backend/app/routes/voice.py:145` (text-to-speech response)
      - `backend/app/routes/query.py:117` and `:216` (ask with audio)
      - Done: centralized `config.build_audio_url()` + `AUDIO_ROUTE_PREFIX`;
        all three call sites and the Swagger example updated.
- [x] **Fix Docker port mismatch.** Dockerfile exposes/runs 7860; compose uses
      8000. Standardize on 8000.
      - `backend/Dockerfile:47,50,53`
      - `backend/docker-compose.yml:58,68`
      - Done: Dockerfile `EXPOSE`/`CMD`/healthcheck now use 8000 + `/health`.
- [x] **Fix Docker Mongo env var.** Compose passes `MONGODB_URL`/`MONGO_*`;
      app reads `MONGODB_URI`. Align compose to `MONGODB_URI` (and pass
      `DATABASE_NAME`).
      - `backend/docker-compose.yml:34` → `backend/app/config.py` (`MONGODB_URI`)
      - Done.
- [x] **Pass missing secrets through compose.** Add `ELEVENLABS_API_KEY`,
      `JWT_SECRET_KEY`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`,
      `GOOGLE_REDIRECT_URI`, `FRONTEND_URL`, plus cookie/OpenAI/Whisper/
      chunking vars. Done.
- [x] **Fix `.env.example` key names.** `JWT_EXPIRE_MINUTES` → the name
      `config.py` actually reads (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`); align
      `AUTH_COOKIE_NAME` default (`voxdocs_access_token`). Also added
      `APP_ENV`/`STRICT_STARTUP`. Done.
      - `backend/.env.example:32` vs `backend/app/config.py:38`
- [x] **Make `MAX_UPLOAD_SIZE` configurable.** Read from env instead of the
      hardcoded 50 MB. `MAX_CHUNK_SIZE`/`CHUNK_OVERLAP` done too.
      - `backend/app/config.py:92`
- [x] **Fail fast on DB errors (configurable).** Startup now raises when
      `STRICT_STARTUP` is true (default in production); dev can opt out.
      - `backend/app/main.py` startup event
- [x] **Sanitize upload/audio filenames.** New `app/utils/files.py` with
      `sanitize_filename` + `safe_stored_filename` (basename + UUID prefix);
      used by upload and STT/TTS download routes.
      - `backend/app/routes/upload.py:91`
      - `backend/app/routes/voice.py:76`
- [x] **Fix voice MIME check.** Base type compared before `;`; expanded to
      include mp3/wav/x-wav/m4a/x-m4a/ogg. Done.
      - `backend/app/routes/voice.py:58`
- [x] **Root README.** Replaced the empty `README.md` with overview +
      quickstart + env matrix + API map + link to `plan.md`. Done.

### Acceptance criteria
- TTS/ask audio links return HTTP 200 when fetched directly.
- `docker compose up --build` starts app + Mongo, app connects to Mongo, and
  `/health` returns healthy from inside the container.
- Uploading a file named `../../evil.pdf` stays inside `uploads/`.
- `audio/webm;codecs=opus` upload is accepted by STT.

---

## Phase P1 — Backend Correctness & AI/RAG Hardening

**Goal:** Fix algorithmic, concurrency, and performance defects in the RAG
pipeline and the LLM/voice call paths.

**Effort:** 3–5 days

### Tasks
- [x] **Switch LLM provider to Groq `openai/gpt-oss-120b`.** Uses the
      OpenAI-compatible endpoint via `AsyncOpenAI(base_url=GROQ_BASE_URL)`.
      Embeddings stay on OpenAI and STT stays on Whisper.
      - `config.py`: `GROQ_API_KEY`, `GROQ_BASE_URL`, `GROQ_MODEL`,
        `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`, `LLM_MAX_RETRIES`.
      - `services/rag_service.py`: `_generate_answer()` (async).
- [x] **Non-blocking I/O.** `AsyncOpenAI` for embeddings/LLM/STT,
      `httpx.AsyncClient` for ElevenLabs, `asyncio.to_thread` for PDF/chunking/
      file I/O and librosa duration.
- [x] **Reuse singletons.** `dependencies/services.py` builds one RAG service
      (embedding client + vector store + LLM client) cached on `app.state`,
      initialized in startup and closed on shutdown; routes inject via
      `Depends`.
- [x] **Replace vector store with Qdrant (decision #2).**
      `utils/vector_store.py` defines `BaseVectorStore` + `QdrantVectorStore`
      (upsert/search/delete, per-user payload filter, cosine) and a local
      `FaissVectorStore` (numpy) fallback selected by `VECTOR_STORE`.
- [x] **Replace append-only behavior.** Deterministic point IDs from
      `(user_id, document_id, chunk_index)` overwrite on re-upload; document
      deletion removes vectors + Mongo row + file.
- [x] **Fix confidence scoring.** Cosine similarity per hit, clamped to
      `[0, 1]`, averaged; documented in `clamp_confidence()`.
- [x] **Return chunk text as sources.** `sources` are citation strings with
      filename, chunk index, page, and a text snippet (frontend-compatible).
- [x] **Prompt hardening.** System prompt forbids outside knowledge, treats
      context as untrusted, requires `[S#]` citations; context truncated to
      `MAX_CONTEXT_TOKENS` minus output budget.
- [x] **Better chunking.** Token-based (`tiktoken`, ~4 chars fallback),
      sentence-aware, overlap clamped below chunk size with guaranteed progress.
- [x] **Embedding model consistency.** Qdrant stores model + dimension in a
      sibling `*__meta` collection and refuses mismatched model/dimension.
- [x] **Error mapping.** OpenAI/Groq/ElevenLabs/Qdrant failures become clean
      502/503 `UpstreamServiceError` responses (global handler), with SDK
      retry/backoff.
- [x] **Offline tests added** (`backend/tests`): chunking bounds/pages,
      idempotent upsert, per-user isolation, deletion, persistence, confidence
      clamp, source formatting, context budget.

### Acceptance criteria
- Load test with N concurrent asks keeps p95 latency stable; event loop not
  blocked (verify with `asyncio` debug or a profiler).
- Re-uploading the same PDF does not grow the index with duplicates.
- Deleting a document removes its vectors and it no longer appears in answers.
- Confidence is within [0,1] and correlates with retrieval quality on a fixture.

**Status:** code complete and offline-verified (`pytest` 13 passed, flake8
clean, 27 routes, compose valid). Qdrant is wired but needs a live-server test;
the concurrency load test is deferred to the load-testing work. Sessions/messages
remain global — that is P2.

---

## Phase P2 — Database & Multi-Tenancy (highest priority correctness)

**Goal:** Make every piece of data owned by a user. This is the most important
gap: today all users share sessions, documents, and one global vector index.

**Effort:** 4–6 days

### Tasks
- [ ] **Add ownership fields.**
      - `User` already exists. Add `user_id: str` (indexed) to
        `Session`, `Message`, `Document`.
      - `backend/app/db/models.py:32,49,69`
- [ ] **Scope all queries by user.**
      - `chat_service.py:66` `find_all()` → `find(Session.user_id == uid)`
      - `document_service.py:69` `find_all()` → filter by user
      - Propagate `current_user` from routes into services.
      - `backend/app/routes/session.py`, `documents.py`, `query.py`, `upload.py`
- [ ] **Qdrant with strict per-user isolation (decision #2 + #8).** Every
      point carries a `user_id` payload; **all** search/upsert/delete calls
      filter by `user_id`. Use one collection `voxdocs_chunks` (or
      per-tenant collections if scale demands). Enforce at the service layer
      so no route can query without a tenant scope.
      - `backend/app/config.py:71`, `backend/app/utils/embeddings.py:122`,
        `backend/app/services/rag_service.py`
- [ ] **Enforce ownership in sessions/history endpoints.** A user must never
      404-vs-200 leak another user's session IDs; return 404 uniformly.
- [ ] **Tenant guard dependency.** Add a `get_tenant_scope(current_user)`
      dependency and make services require it; code review must reject any
      unscoped `find_all()`/Qdrant search.
- [ ] **Migrations strategy.** Introduce a migration path (Alembic is
      SQL-only; for Beanie use a small migration script or `motor` backfill) to
      add `user_id` to existing rows and backfill from a designated owner.
- [ ] **Schema/index review.** Compound indexes: `(user_id, created_at)`,
      `(user_id, uploaded_at)`, unique `(user_id, email)` if multi-tenant
      emails allowed, etc. Session has no user index today.
- [ ] **Soft delete / cascade.** Deleting a session deletes its messages
      (already partial); deleting a user cascades documents + Qdrant points +
      stored files.
- [ ] **Retention = keep forever (decision #7).** Do **not** auto-purge PDFs
      or generated audio. Instead: durable object storage (S3/GCS), lifecycle
      protection, per-user storage accounting, and backup/restore. Only clean
      up *orphaned temp* files from failed requests.

### Acceptance criteria
- Two users can never see each other's sessions, documents, or answers (write
  an integration test asserting isolation).
- Vector store for user A cannot produce sources from user B's PDFs.
- Migration script is idempotent and documented.

---

## Phase P3 — Security Hardening

**Goal:** Close the security gaps found in review and meet basic OWASP hygiene.

**Effort:** 3–4 days

### Tasks
- [ ] **Secrets management.** Remove default JWT fallback; require
      `JWT_SECRET_KEY` in non-dev. Validate length/entropy at startup.
      - `backend/app/config.py`
- [ ] **Cookie policy.** `Secure=true`, `SameSite` configurable; set proper
      domain; CSRF strategy for cookie-auth (double-submit token) since
      `SameSite=Lax` + credentialed CORS can be risky.
- [ ] **Token lifecycle — access + refresh + revocation (decision #3).**
      Short-lived access token (e.g. 15 min) + rotating refresh token (httpOnly,
      separate cookie), a `refresh_tokens` collection with hashed tokens +
      `jti` denylist, and real logout/session revocation. Add `/auth/refresh`.
      - `backend/app/services/auth_service.py`, `backend/app/routes/auth.py`,
        `backend/app/config.py`
- [ ] **Password reset via Resend (decision #10).** Only password reset (no
      email verification). Add `POST /auth/forgot-password` +
      `POST /auth/reset-password` with single-use, expiring, hashed tokens and
      Resend email delivery. Add `RESEND_API_KEY`, `EMAIL_FROM`.
      - new `backend/app/services/email_service.py`, `routes/auth.py`
- [ ] **Per-user usage caps (decision #11).** Enforce and track quotas per
      account: chat requests/day, tokens/month, uploads/day, storage bytes,
      TTS characters/month. Add a `usage` model + increment on each call; return
      429 with remaining quota. Admin-configurable limits.
      - new `backend/app/db/models.py` (`Usage`), middleware or service guard.
- [ ] **Password policy & throttling.** Min length enforced; add login rate
      limiting / lockout. Add `slowapi` or gateway-level limits.
- [ ] **Rate limiting & quotas globally.** Per-IP and per-user limits on
      `/ask`, `/upload`, `/voice/*`; enforce provider budget guard
      (Groq/OpenAI/ElevenLabs) per user and globally.
- [ ] **Upload safety.** Verify real MIME via magic bytes (not just client
      header); enforce size after read; virus/PDF-bomb considerations; store
      outside web root; randomize names (P0).
- [ ] **Input validation.** Validate `session_id` is a valid ObjectId before
      use; reject malformed IDs cleanly (currently `ObjectId()` can throw 500).
      - `backend/app/services/chat_service.py` `get_session`, `delete_session`.
- [ ] **Security headers.** Add HSTS, `X-Content-Type-Options`, CSP,
      `Referrer-Policy` via middleware.
- [ ] **CORS correctness.** Explicit allowed origins; no wildcard with
      credentials.
- [ ] **PII/logging.** Stop logging sensitive content; scrub tokens; add
      structured logging with request IDs.
- [ ] **Dependency scanning.** Add `pip-audit` + `npm audit` to CI; pin and
      update dependencies (FastAPI/OpenAI versions are old).
- [ ] **Google OAuth hardening.** Validate `state` (already done), verify
      redirect URI, handle `OAUTHLIB_INSECURE_TRANSPORT` only in dev, use
      async HTTP.

### Acceptance criteria
- No default secret can reach production (startup guard + CI env check).
- Auth endpoints are rate-limited; 429 on abuse.
- Security headers present on responses (verified by test).
- `pip-audit` / `npm audit` report no high/critical findings (or documented
  exceptions).

---

## Phase P4 — Voice: True End-to-End STT/TTS Experience

**Goal:** Turn the two disconnected voice tools into a real hands-free
"speak your question, hear the answer" loop, and make audio robust.

**Effort:** 4–6 days

### Tasks
- [ ] **Frontend recording UI.** Browser `MediaRecorder` in `VoicePage` (and a
      mic button on `AskPage`) with permission handling, waveform/level meter,
      start/stop/cancel, and upload as `Blob`.
- [ ] **STT → Ask → TTS orchestration.** One action: record → `/voice/speech-to-text`
      → prefill/auto-send question (session-aware) → receive answer →
      `/voice/text-to-speech` → auto-play.
- [ ] **Server-side audio pipeline.** Normalize audio (ffmpeg already in
      Dockerfile) before Whisper; support more MIME types; enforce 25 MB and
      duration limits; clean temp files in `finally`.
- [ ] **Multilingual support (decision #9).** Remove hardcoded `language="en"`;
      auto-detect or accept a `language` param for STT (`voice_service.py`).
      Configure TTS to **ElevenLabs `eleven_multilingual_v2`** with a
      language-appropriate voice.
- [ ] **TTS robustness.** Handle ElevenLabs quota/429/timeouts; cache audio by
      hash; configurable voice/model; fall back gracefully; async client.
- [ ] **Audio storage & delivery (keep forever — decision #7).** Persist
      generated + uploaded audio in durable per-user object storage (S3/GCS),
      not ephemeral disk. Deliver via authenticated, per-user authorized fetch
      (keep the auth-protected route; do not expose public URLs).
- [ ] **Streaming TTS (optional/bonus).** Stream audio chunks for lower latency.
- [ ] **Accessibility.** Captions/transcript always shown; keyboard controls.

### Acceptance criteria
- Press mic → speak → answer is spoken back, all in the UI without copy/paste.
- Recording works in Chrome + Firefox (including `codecs=opus`).
- STT rejects >25 MB with a clear message; TTS failure degrades gracefully.

---

## Phase P5 — Frontend UI/UX & Product Polish

**Goal:** Make the app feel complete and coherent; fix UX gaps and pass
accessibility basics.

**Effort:** 4–6 days

### Tasks
- [ ] **Chat-first single view (decision #12).** Merge Ask + Sessions into one
      chat view where a session is auto-created/selected (no manual session-ID
      entry). Sidebar lists conversations; main pane is the thread.
      `frontend/src/pages/AskPage.jsx`, `SessionsPage.jsx`.
- [ ] **Message thread UI.** Render conversation bubbles, timestamps, sources,
      confidence, copy button, "play answer" (TTS), markdown rendering
      (sanitized), streaming/typing indicator.
- [ ] **Upload UX.** Drag-and-drop, multi-file, progress %, list with status
      (processing/ready/failed), delete document action.
- [ ] **Documents UX.** Search/filter, pagination, open preview, delete,
      re-index button. `frontend/src/pages/DocumentsPage.jsx`.
- [ ] **Loading/empty/error states** consistently across all pages (mostly
      present — standardize).
- [ ] **Toasts on all mutations** (upload, delete, ask, session create) —
      `AuthContext` toasts exist; wire them everywhere.
- [ ] **Responsive design audit** (mobile sidebar drawer, touch targets).
      `frontend/src/components/Sidebar.jsx`, `Navbar.jsx`, `AppLayout.jsx`.
- [ ] **Accessibility.** Labels, focus traps for modals, contrast, ARIA on
      interactive icons, `prefers-reduced-motion`.
- [ ] **Auth UX.** Show Google account linking, session expiry handling
      (auto-redirect to login on 401 from API interceptor), password rules
      hint, loading states.
- [ ] **Global 401 interceptor.** In `frontend/src/api.js`, on 401 clear auth
      context and redirect to `/login` (avoid silent broken states).
- [ ] **Dark mode (decision #12).** Implement light/dark theme toggle (persisted
      preference, Tailwind `class` strategy); not a gate but requested.
- [ ] **Empty onboarding.** First-run guidance: "upload a PDF to begin."

### Acceptance criteria
- New user can onboard end-to-end without ever seeing a raw "session ID" field.
- All async actions show progress; failures show actionable errors.
- Lighthouse accessibility ≥ 90 on main pages; keyboard-only usable.

---

## Phase P6 — Testing, QA & Observability

**Goal:** Introduce a real test suite and monitoring so changes are safe.

**Effort:** 5–7 days (can overlap P1–P5)

### Tasks
- [ ] **Backend unit tests.** `pytest` + `pytest-asyncio` + `httpx`:
      - auth (signup/login/JWT/cookie/Google mock)
      - upload validation + path sanitization
      - chunking + embeddings (mock OpenAI)
      - RAG query (mock Qdrant + Groq responses)
      - session/document CRUD + **strict tenant isolation**
      - usage-cap enforcement; password-reset token flow (mock Resend)
      - voice (mock Whisper/ElevenLabs)
      - Use `mongomock-motor`/test Mongo + Qdrant test container or mocks.
- [ ] **Contract/API tests.** Snapshot OpenAPI; assert endpoints + schemas.
- [ ] **Frontend tests.** `vitest` + React Testing Library: AuthContext,
      ProtectedRoute, Ask flow, Upload, api error mapping; Playwright E2E for
      the golden path (signup → upload → ask → history).
- [ ] **CI pipeline — GitHub Actions (decision #13).** Backend lint
      (`ruff`/`flake8`), type check (`mypy`), tests; frontend lint + build +
      tests; `pip-audit`, `npm audit`; **enforce coverage gate (≥ 70%)** and
      block merge on failure. Required status checks on `main`.
- [ ] **Lint/format config.** `black`/`ruff` (backend), ESLint + Prettier
      (frontend); pre-commit hooks.
- [ ] **Observability.** Structured JSON logs with request IDs; `/health` +
      `/ready` (DB/vector check); Prometheus metrics or OpenTelemetry traces;
      error tracking (Sentry). Time OpenAI/Whisper/ElevenLabs calls.
- [ ] **Test data fixtures.** Small sample PDFs + audio for deterministic tests.
- [ ] **Load test.** k6/Locust on `/ask` and `/upload`; document limits.

### Acceptance criteria
- `make test` (or CI) runs backend + frontend tests green with coverage gate.
- Golden-path E2E passes in CI on every PR.
- `/ready` reflects DB + vector store status.

---

## Phase P7 — Deployment, DevOps & Documentation

**Goal:** Make it deployable and operable with one path, plus real docs.

**Effort:** 4–5 days

### Tasks
- [ ] **Fix & verify Docker.** Single source of truth for port + env
      (see P0). Multi-stage build, non-root user, `.dockerignore`, healthcheck
      on the real port. Add a `docker-compose.prod.yml` (no `--reload`,
      gunicorn/uvicorn workers, restart policies).
- [ ] **Cloud deploy on AWS or GCP (decision #4).** Pick one and codify it:
      - **AWS:** ECS Fargate (or App Runner) + ALB + ACM TLS + ECR + Secrets
        Manager + CloudWatch. Frontend on S3 + CloudFront (or same container).
      - **GCP:** Cloud Run + Artifact Registry + Secret Manager + Cloud
        Logging/Monitoring; frontend on Firebase Hosting/Cloud Storage + CDN.
      - Provide **Terraform** (preferred) or documented console steps.
- [ ] **Config profiles.** Dev vs prod settings; required-env validation at
      boot; `.env.example` complete and accurate.
- [ ] **Domain + TLS (decision #14).** Point your domain at the load balancer /
      CDN; certificates; set `FRONTEND_URL`, CORS origins, and Google OAuth
      redirect URIs to the real domain.
- [ ] **Qdrant in deploy (decision #2).** Use **Qdrant Cloud** (recommended) or
      a self-hosted Qdrant container with a persistent volume; API key in
      secrets; backup/snapshot policy documented.
- [ ] **Database operations (decision #5).** Keep **MongoDB Atlas**: backups,
      TLS, IP allow-list (or PrivateLink), least-privilege DB user; migration
      step in the deploy pipeline.
- [ ] **Storage for PDFs/audio (decision #7).** Durable object storage on
      S3/GCS with server-side encryption, per-user prefixes, and lifecycle
      protection (no auto-delete). Serve via authenticated backend endpoints or
      short-lived presigned URLs.
- [ ] **CI/CD — GitHub Actions (decision #13).** Build + push images (ECR/Artifact
      Registry); deploy on tag/merge; run migrations; smoke test `/health` and
      `/ready` post-deploy; rollback strategy.
- [ ] **Secrets in CI/CD.** Use GitHub Environments/secrets + cloud secret
      manager (no `.env` in repo).
- [ ] **Documentation set.** Root `README.md` (overview, features, quickstart,
      architecture, env matrix, screenshots); `DEPLOYMENT.md`;
      `ARCHITECTURE.md`; `SECURITY.md`; API docs consistency (dedupe the many
      overlapping `API_*`/`MONGODB_*` docs in `backend/`).
- [ ] **Makefile / scripts.** `setup`, `dev`, `test`, `lint`, `build`,
      `migrate`, `deploy` targets.
- [ ] **Cost & quotas.** Document Groq/OpenAI/Whisper/ElevenLabs/Qdrant/Atlas
      cost model; wire per-user caps (P3) to billing alerts.

### Acceptance criteria
- Fresh clone → documented commands → running stack in < 15 min.
- CI deploys to a staging environment on merge; smoke tests pass.
- README lets a new dev understand and run the project without asking.

---

## Release Gate (Definition of Done for "Production-Ready")

Ship only when **all** true:
- [ ] P0–P3 complete: no known high-severity bugs/security issues open.
- [ ] Strict multi-tenant isolation proven by tests (Mongo + Qdrant).
- [ ] CI green (GitHub Actions) with coverage ≥ 70% and E2E golden path.
- [ ] Cloud deploy live on AWS or GCP with domain + TLS, healthchecks passing.
- [ ] Groq LLM, Qdrant, Atlas, Resend, ElevenLabs all wired via secrets.
- [ ] Observability: logs + metrics + error tracking wired.
- [ ] Per-user usage caps enforced; billing alerts configured.
- [ ] Docs: README, DEPLOYMENT, ARCHITECTURE, SECURITY complete.
- [ ] Dependency audit clean (or exceptions documented).
- [ ] Load test meets agreed latency/throughput targets.

---

## Suggested sequencing & timeline (single dev)

| Sprint | Phases | Focus |
|--------|--------|-------|
| 1 (wk 1) | P0 | Kill known bugs, fix Docker/env, unblock deploys |
| 2 (wk 2) | P2 | Multi-tenancy + per-user vectors (highest risk) |
| 3 (wk 3) | P1 | RAG correctness, async I/O, delete/re-index |
| 4 (wk 3–4) | P3 | Security hardening |
| 5 (wk 4–5) | P4 | Voice loop end-to-end |
| 6 (wk 5–6) | P5 | UX/chat unification + polish |
| 7 (wk 6–7) | P6 | Tests + CI + observability (start earlier) |
| 8 (wk 7–8) | P7 | Prod deployment + docs + release gate |

> P6 (testing) and P7 (CI bits) should be started incrementally in week 1 so
> every later phase lands with tests, not "tests later".

---

## 10. Priority matrix (impact × effort)

| Item | Impact | Effort | Phase |
|------|--------|--------|-------|
| Multi-tenant data isolation | 🔴 Critical | M | P2 |
| Per-user vector store | 🔴 Critical | M | P2 |
| Path traversal filenames | 🔴 Critical | S | P0 |
| Docker broken (port/env) | 🟠 High | S | P0 |
| Audio URL 404 | 🟠 High | S | P0 |
| Blocking event loop | 🟠 High | M | P1 |
| No document delete/re-index | 🟠 High | M | P1/P2 |
| No tests / CI | 🟠 High | L | P6 |
| JWT secret / token lifecycle | 🟠 High | M | P3 |
| Voice not end-to-end | 🟡 Medium | L | P4 |
| Session-ID UX gap | 🟡 Medium | S | P5 |
| Confidence heuristic | 🟡 Medium | S | P1 |
| Rate limiting | 🟡 Medium | M | P3 |
| Observability | 🟡 Medium | M | P6 |
| Empty root README | 🟢 Low | S | P0/P7 |

---

## 11. Bug → phase traceability

| ID | Bug | Location | Phase |
|----|-----|----------|-------|
| B1 | Audio URL wrong prefix (`/audio` vs `/voice/audio`) | `routes/voice.py:145`, `routes/query.py:117,216` | P0 |
| B2 | Docker port mismatch (7860 vs 8000) | `Dockerfile:47,50,53`, `docker-compose.yml:58,68` | P0 |
| B3 | Compose uses `MONGODB_URL`; app reads `MONGODB_URI` | `docker-compose.yml:34`, `config.py` | P0 |
| B4 | Env key mismatches (`JWT_EXPIRE_MINUTES`, cookie name) | `.env.example:32`, `config.py:38` | P0 |
| B5 | Hardcoded `MAX_UPLOAD_SIZE` | `config.py:92` | P0 |
| B6 | Path traversal via `file.filename` | `routes/upload.py:91`, `routes/voice.py:76` | P0 |
| B7 | Voice MIME rejects `;codecs=opus` | `routes/voice.py:58` | P0 |
| B8 | App boots despite Mongo failure | `app/main.py` startup | P0 |
| B9 | Blocking LLM/TTS in async | `rag_service.py:159,180`, `voice_service.py:166` | P1 |
| B10 | FAISS append-only / per-request reload | `utils/embeddings.py`, route DI | P1 |
| B11 | Weak confidence heuristic | `rag_service.py` `query()` | P1 |
| B12 | No user ownership → cross-user leak | `db/models.py:32,49,69`, `chat_service.py:66`, `document_service.py:69` | P2 |
| B13 | Global shared vector index | `config.py:71`, `utils/embeddings.py:122` | P2 |
| B14 | No document delete/re-index | `routes/documents.py` | P1/P2 |
| B15 | Default JWT secret, weak token lifecycle | `config.py`, `auth_service.py` | P3 |
| B16 | No rate limiting / audit | routes | P3 |
| B17 | Voice tools not integrated | `pages/VoicePage.jsx`, `AskPage.jsx` | P4 |
| B18 | Manual session-ID UX | `pages/AskPage.jsx` | P5 |
| B19 | No global 401 handling in FE | `frontend/src/api.js` | P5 |
| B20 | No tests/CI/observability | repo-wide | P6 |
| B21 | Deployment/docs gaps | Docker, docs | P7 |

---

## 12. Target architecture after remediation

```
                         ┌─────────────────────────┐
   React SPA (chat-first)│  AuthContext + 401 guard │
                         └───────────┬─────────────┘
                                     │ HTTPS / httpOnly cookie
                         ┌───────────▼─────────────┐
                         │  Reverse proxy (TLS)    │
                         └───────────┬─────────────┘
                                     │
        ┌────────────────────────────▼────────────────────────────┐
        │  FastAPI (app.state singletons, async I/O, rate-limited) │
        │  Auth → TenantScope → routes → services                  │
        └───────┬───────────────┬─────────────────┬───────────────┘
                │               │                 │
        ┌───────▼──────┐ ┌──────▼───────┐  ┌──────▼───────────┐
        │ MongoDB Atlas│ │  Qdrant      │  │ Groq (LLM) +     │
        │ (user-scoped,│ │ (user_id     │  │ OpenAI (embed/   │
        │  backups)    │ │  payload)    │  │ Whisper) + 11Labs│
        └──────────────┘ └──────────────┘  └──────────────────┘
                Observability: structured logs + metrics + traces + Sentry
```

**Decisions are final (see "Locked decisions" at top).** Summary:
- Vector store = **Qdrant** (user_id payload filter), auth = **access+refresh+
  revocation**, deploy = **AWS or GCP**, DB = **MongoDB Atlas**, LLM =
  **Groq `openai/gpt-oss-120b`**, storage = **durable (keep forever)**,
  email = **Resend (password reset only)**, caps = **per-user quotas**.

---

## 13. Risks & mitigations

| Risk | Mitigation |
|------|------------|
| Multi-tenancy migration breaks existing data | Idempotent backfill script; test on copy; assign legacy rows to an owner |
| Qdrant isolation bug leaks cross-tenant data | Centralize tenant filter, forbid raw searches in review, isolation tests in CI |
| Groq model/endpoint limits or outages | Abstract LLM client; configurable fallback provider; retries/backoff |
| Blocking→async refactor regressions | Land behind tests (P6 started early); incremental per-service changes |
| Provider cost overruns (Groq/OpenAI/Whisper/ElevenLabs/Qdrant) | Per-user caps (P3), caching, token budgets, billing alerts |
| Keeping PDFs/audio forever grows storage cost | Per-user storage caps + accounting; cheap object storage (S3/GCS); monitor growth |
| Docker rewrite churn | Single source of truth for ports/env; one compose file + prod override |
| Scope creep in UI polish | Timebox P5; ship chat unification + a11y first, extras optional |

---

## 14. Immediate next actions (this week)

1. Do **P0** end-to-end (bugs are small and unblock everything, incl. Docker).
2. Create accounts/key placeholders: **Groq**, **Qdrant Cloud**, **MongoDB
   Atlas**, **Resend**, **ElevenLabs**, and the chosen **AWS/GCP** project.
3. Stand up **CI skeleton** (P6) so P1–P5 land with tests from day one.
4. Add tenant `user_id` fields + a backfill migration *before* touching models
   broadly (P2), then swap FAISS → Qdrant (P1/P2).
5. Swap LLM to Groq `openai/gpt-oss-120b` behind a thin provider abstraction so
   the model/endpoint is config-driven (P1).
