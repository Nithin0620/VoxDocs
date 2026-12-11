# VoxDocs Landing Page Design Spec

## Goal
Create a public, light-themed, high-craft animated landing page for **VoxDocs** at `/` that tells the end-to-end story of every VoxDocs feature with smooth delayed scrolling, moving objects, and a strict **2-color + white** palette.

## Routing & Auth Integration
- `/` is the public landing page for all visitors (`LandingPage.jsx`).
- `/dashboard` hosts the authenticated `Home.jsx` overview inside `ProtectedRoute` + `AppLayout`.
- `Sidebar.jsx`, `AuthPage.jsx`, and `AuthCallbackGuard.jsx` redirect/link to `/dashboard` instead of `/`.
- Landing header is auth-aware: shows **Sign In** (`/login`) + **Get Started** (`/signup`) for guests, or **Open Dashboard** (`/dashboard`) for authenticated users.

## Visual System (Strict 2-Color + White)
- **Canvas:** `#FFFFFF` (Pure White)
- **Color 1 (Primary Ink & Structure):** `#0D1F1A` (Deep Forest), with alpha steps (`0.72`, `0.50`, `0.12`, `0.04`) for hierarchy, borders, and subtle surfaces.
- **Color 2 (Signature Accent):** `#0F9D7A` (Muted Emerald), with alpha steps (`0.14`, `0.08`, `0.04`) for active highlights, waveforms, and status indicators.
- **Typography:** `Space Grotesk` (display/headings) and `Manrope` (body), already loaded in `index.css`.

## Motion & Smooth Scroll Architecture
- **Lenis** (`lenis` package) wraps the landing page with `lerp: 0.075`, smooth wheel inertia, and smooth anchor navigation.
- **Framer Motion** (`framer-motion` package) powers:
  - Scroll-scrubbed parallax (`useScroll` + `useTransform`) on floating document sheets, vector lattice nodes, and acoustic rings.
  - Persistent scroll progress rail along the top/side.
  - Viewport-triggered staggered reveals and continuous ambient floating loops.
  - Interactive animated pipeline stages and continuous tech-stack marquee.

## Landing Page Sections
1. **Sticky Minimalist Header:** VoxDocs acoustic mark, smooth-scroll section links (`Pipeline`, `Capabilities`, `Architecture`), and auth-aware CTA.
2. **Hero ("Speak to your documents"):** Split editorial layout with kinetic typography, primary/secondary CTAs, and an interactive **PDF -> Vector -> Voice** animated stage with parallax floating cards and live emerald soundbars.
3. **End-to-End 5-Stage Pipeline (Scroll-Animated):**
   - **01 Upload & Chunking:** PDF sheet slicing into overlapping token chunks.
   - **02 Vector Indexing:** Chunks snapping into Qdrant / FAISS vector nodes.
   - **03 RAG Q&A (Groq LLM):** Retrieved chunks lighting up into a cited answer with confidence score.
   - **04 Whisper Speech-to-Text:** Mic pulse morphing soundwaves into a transcribed query.
   - **05 ElevenLabs Text-to-Speech:** Synthesized voice playback with expanding acoustic rings.
4. **Workspace & Security Capabilities:**
   - **Persistent Chat Sessions:** Multi-turn history with saved sources and confidence badges.
   - **Document Library & Stats:** Live chunk/embedding counters and instant document deletion.
   - **Auth & Per-User Isolation:** Email/password, Google OAuth, JWT cookies, and per-user vector payload filtering.
5. **Architecture Marquee & Closing CTA:** Continuous two-tone tech-stack strip (`FastAPI · MongoDB · Qdrant · Groq · OpenAI Whisper · ElevenLabs · React`) followed by a Deep Forest (`#0D1F1A`) closing CTA card and minimal footer.
