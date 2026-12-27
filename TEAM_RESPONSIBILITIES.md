# Team Responsibilities & Workflow — CivicMind AI

This project is built by a **2-person engineering team** assisted by AI agents. Clear ownership lets both developers work in parallel every week without stepping on each other's code.

---

## 1. Division of Ownership

### Team Member 1 — Frontend Web, Android Mobile & UI/UX Lead
**Owned Directories:** `apps/web/`, `apps/mobile/`, `packages/shared/` (UI/i18n parts)

**Core Responsibilities:**
- **Design System & UI/UX:** Build a clean, trustworthy government-tech interface (consistent color palette, accessible typography, mobile-first responsive layout, avoiding generic templates).
- **Bilingual UI (`en` & `mr`):** Maintain `react-i18next` translation files and language switcher across Web and Android.
- **Authentication & Role Interfaces:** Login, Registration, Protected Routes, token refresh handling, and role-aware navigation (`citizen`, `content_manager`, `admin`).
- **Citizen Pages (Web):** Landing page, Citizen Dashboard, Profile Editor, Scholarship Discovery, Agriculture Dashboard, Citizen Welfare Dashboard, Scheme Details & Eligibility Checker, Saved Schemes, AI Assistant Chat, and Metasearch Interface.
- **Operational Pages (Web):** Content Management Dashboard (scheme editor, PDF uploader, verification queue) and Admin Dashboard (user management, analytics, AI & audit logs).
- **Android Mobile App (Phase 6):** Build the React Native (Expo) Android app reusing `packages/shared` types, Zod schemas, and API hooks.
- **Frontend Testing:** Write Vitest / React Testing Library tests for critical components and forms.

---

### Team Member 2 — Backend, Database, RAG & Metasearch Lead
**Owned Directories:** `backend/`, `infra/`

**Core Responsibilities:**
- **FastAPI Backend & Security:** Application architecture, JWT authentication, refresh token rotation, RBAC dependencies, rate limiting, structured logging, and OpenAPI schema hygiene.
- **MongoDB Architecture:** Connection lifecycle, repository layer, compound indexes, TTL indexes, Atlas Vector Search & Full-Text Search index setup, and verified Maharashtra seed data.
- **Deterministic Eligibility Engine:** Rule evaluation logic and personalized scheme recommendation scoring.
- **Centralized RAG Pipeline:** PDF/HTML extraction (with OCR fallback for scanned Marathi GRs), Unicode cleaning, chunking, multilingual embeddings, hybrid retrieval (Vector + BM25 + RRF), anti-hallucination prompting, and LLM provider adapters (Gemini / Groq / Ollama).
- **Independent Metasearch Module:** SearXNG Docker setup, multi-provider async adapters, deduplication, government domain trust ranking, and MongoDB TTL caching.
- **CMS & Admin APIs:** Document upload storage, background ingestion jobs, verification workflows, analytics aggregations, and audit logging.
- **Backend & RAG Testing:** Write `pytest` unit/integration suites and maintain the Golden QA RAG evaluation benchmark.

---

### Shared Responsibilities (Both Team Members)
- **API Contract Alignment:** Review any changes to `API_DESIGN.md` together before coding; regenerate TypeScript types in `packages/shared` whenever endpoints change.
- **Pull Request Reviews:** Every PR is reviewed by the other teammate before merging into `develop`.
- **Verified Data Curation:** Collaboratively collect and verify official Maharashtra & Central government PDFs/links (MahaDBT, Krishi Vibhag, MyScheme) and double-check Marathi translations.
- **Integration Testing & Deployment:** Test full user journeys together at the end of every phase and co-manage production deployment.

---

## 2. GitHub Branching & PR Workflow

Keep Git history clean and conflict-free using a simple 3-tier branch model:

```text
main        ──▶ Production-ready, always runnable & tested (protected)
  └── develop ──▶ Active integration branch for the current phase
        ├── feat/auth-jwt-backend          (Member 2)
        ├── feat/web-login-profile-ui      (Member 1)
        ├── feat/rag-hybrid-retrieval      (Member 2)
        └── feat/web-scholarship-dashboard (Member 1)
```

### Branch Naming Rules
- Features: `feat/<module>-<short-description>` (e.g., `feat/metasearch-searxng-adapter`)
- Bug fixes: `fix/<module>-<short-description>` (e.g., `fix/rag-marathi-unicode`)
- Docs/Chore: `docs/<topic>` or `chore/<topic>`

### Pull Request Checklist (Required Before Merging)
1. Branch is up to date with `develop`.
2. Automated CI passes (linting, type-checks, unit tests).
3. No hardcoded API keys, passwords, or `.env` files committed.
4. If backend schemas changed, `packages/shared` OpenAPI types are updated.
5. At least one screenshot (for UI PRs) or curl/Swagger test output (for API PRs) is included in the PR description.
6. The application still starts and runs cleanly.

---

## 3. Practical Collaboration Cadence for a Learning Team

- **Start of Each Phase (30 min):** Walk through the phase's endpoints in `API_DESIGN.md`, agree on exact JSON shapes, and split tasks.
- **During the Phase:** Member 1 builds UI against typed mock data (or live local Docker backend) while Member 2 implements and tests the endpoints.
- **Mid-Phase Integration Check:** Connect Web/Mobile to the live FastAPI endpoints early—never wait until the last day of a phase to integrate.
- **End-of-Phase Demo:** Run the full app locally via `docker compose up`, verify all exit criteria, merge `develop` -> `main`, and tag the release (`v0.1.0-phase1`, `v0.2.0-phase2`, etc.).
