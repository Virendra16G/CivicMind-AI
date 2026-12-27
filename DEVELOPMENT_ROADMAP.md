# Development Roadmap — CivicMind AI

Every phase ends with a **working, tested, runnable application** compatible with CPU-only local laptops and free-tier cloud services.

---

## 1. Phase-Wise Delivery Plan

### Phase 0: Foundation, Scaffolding & Dev Environment (Sequential — Must Finish First)
**Goal:** Both developers can run the core stack locally on a CPU laptop with one command, with PyMongo Async connected and CI green.
1. Initialize monorepo folder structure (`apps/web`, `apps/mobile`, `packages/shared`, `backend`, `infra`, `.github/workflows`).
2. Create `.env.example` files for `backend/`, `apps/web/`, and `apps/mobile/` documenting all required secrets and CPU-friendly defaults.
3. Configure `infra/docker-compose.yml` with lightweight profiles:
   - Default core: `mongodb/mongodb-atlas-local`, `backend`, `web`.
   - Optional profiles: `--profile search` (SearXNG), `--profile ocr` (Tesseract).
4. Scaffold FastAPI app (`backend/app/main.py`, `core/config.py`, `core/logging.py`, `db/client.py` using **`pymongo.AsyncMongoClient`**) with `/api/v1/health` verifying live MongoDB ping.
5. Add curated initial `official_domains.yaml` allowlist seed and DB index bootstrap script (`backend/app/db/indexes.py`).
6. Scaffold React + TypeScript + Vite + Tailwind CSS + shadcn/ui + `react-i18next` (`en`/`mr`) in `apps/web/`, and `packages/shared` with `openapi-typescript` script.
7. Add GitHub Actions CI (`ruff` + `pytest` for backend; `eslint` + `tsc` + `vitest` for web).
- **Exit Criteria:** `docker compose up` boots cleanly; `/api/v1/health` returns `200 OK` with MongoDB connected; sample unit tests and CI pass.

### Phase 1: Auth, Security Hardening, Citizen Profile & Privacy Rights
**Goal:** Secure Web/Mobile-ready authentication, explicit consent, profile management, and account export/deletion.
- **Backend (Member 2):** `auth` module (JWT access + rotating refresh tokens with `token_family_id` reuse detection, Web CSRF double-submit + `Origin` check, Mobile cookie-less mode, tiered SlowAPI rate limits, lockout), `profiles` module (granular DPDP consent flags, optional Fernet encryption for sensitive fields, strict IDOR ownership checks, `GET /users/me/export`, `DELETE /users/me` cascade delete).
- **Web Frontend (Member 1):** Landing page (clean government-tech UI), Login, Registration, Forgot Password, Email Verification, CSRF-aware API client, Protected & role-based routes, Citizen Dashboard shell, Profile & Privacy/Consent settings page, Account Export/Delete flows, Admin User Management & Audit Log view.
- **Mobile Frontend (Member 1 — Auth Scope Only):** Equivalent authentication & profile screens (`Login`, `Register`, `ForgotPassword`, `Profile`) in Expo React Native using `expo-secure-store` (Android Keystore) and cookie-less `X-Client-Type: mobile` refresh flow. All other mobile domain/AI/metasearch modules remain in Phase 6.
- **Exit Criteria:** Security & auth test suite passes (rotation, replay revocation, CSRF rejection, IDOR rejection, full account cascade deletion).

### Phase 2: Scheme Catalog, Deterministic Eligibility Engine & Domain Dashboards
**Goal:** Verified Maharashtra + Central schemes across all 3 domains with 100% deterministic eligibility checks.
- **Backend (Member 2):** `schemes` & `saved_schemes` modules, pure-Python `EligibilityRuleEvaluator`, personalized recommendation scorer, seed script with 15–20 curator-verified bilingual Maharashtra/Central schemes (`source_verification_status: "verified"`, `last_verified_at`).
- **Web Frontend (Member 1):** Scholarship Discovery, Agriculture Dashboard, Citizen Welfare Dashboard, Scheme Detail & Interactive Eligibility Checker (showing clear pass/fail per rule + `Last Verified` badge), Saved Schemes & Deadline Tracker.
- **Exit Criteria:** Eligibility unit tests cover 100% of rule combinations (income, category, age, domicile, landholding, missing fields) with zero LLM involvement.

### Phase 3: Verified Ingestion, Calibrated Hybrid RAG & Measurable Benchmarks
**Goal:** Bilingual RAG Assistant running smoothly on CPU with calibrated confidence thresholds and measurable quality benchmarks.
- **Backend (Member 2):** `rag` module (URL allowlist + redirect validator, PyMuPDF/pdfplumber/Trafilatura + optional OCR, Devanagari NFC cleaning, chunking, CPU `intfloat/multilingual-e5-base` 768-dim embeddings, 2 Atlas Search/Vector indexes within M0's 3-index cap, RRF hybrid retrieval, deterministic eligibility routing, post-generation citation/URL verifier, provider-agnostic LLM adapter for Gemini/Groq/Ollama, PII-redacted `ai_telemetry_logs`).
- **Calibration & Benchmarking:** Build `backend/tests/rag_eval/golden_qa.json` (60+ EN/MR/cross-lingual/unanswerable queries), calibrate `(\tau_{\text{vec}}, \tau_{\text{rrf}})` via precision-recall analysis, and verify all RAG SLOs (Recall@5 ≥ 85%, Faithfulness ≥ 95%, Citation URL Integrity = 100%, Abstention Accuracy ≥ 95%).
- **Web Frontend (Member 1):** Bilingual AI Assistant UI with domain filters, session history, explicit profile-context consent toggle, clickable verified citation cards with `Last Verified` dates, and thumbs up/down feedback.
- **Exit Criteria:** Automated RAG benchmark suite passes all target SLOs on CPU local dev.

### Phase 4: Independent Metasearch Engine & RAG Integration
**Goal:** Live multi-provider search with allowlist + redirect validation and strict visual separation of official vs. unverified web results.
- **Backend (Member 2):** `metasearch` module (SearXNG + optional Brave/Tavily adapters, URL canonicalization, deduplication, `SourceValidator` with SSRF/redirect checks against `source_registry`, MongoDB 12h TTL cache, `suggest-source` endpoint).
- **Web Frontend (Member 1):** Metasearch UI displaying distinct status badges (`Curator-Verified Official`, `Official Portal — Not Yet Reviewed`, `General Web — Unverified`), freshness dates, "Suggest for Knowledge Base" button, and live fallback button from RAG abstentions.
- **Exit Criteria:** Redirect-spoofing tests fail closed; official vs. general buckets never mix; P95 latency < 4 s.

### Phase 5: Content Management Portal & Least-Privilege Admin Dashboard
**Goal:** Full curator workflow for verifying schemes/documents and admin governance without exposing private citizen PII.
- **Backend (Member 2):** `cms` module (scheme CRUD, verification workflow with staleness dates, PDF upload + ingestion trigger, suggested sources queue) and `admin` module (user/role management with last-admin protection, `source_registry` allowlist management, M0 storage/KPI analytics, PII-redacted AI telemetry viewer, immutable `audit_logs`).
- **Web Frontend (Member 1):** Content Management Dashboard and Admin Dashboard.
- **Exit Criteria:** Uploading and verifying a Maharashtra GR PDF makes it retrievable in RAG with proper `last_verified_at` badge; all admin/CMS actions appear in `audit_logs`.

### Phase 6: Android Mobile Application (`apps/mobile`)
**Goal:** Native Android app built with React Native + Expo sharing `packages/shared` types and connected to the same FastAPI backend.
- **Mobile (Member 1, supported by Member 2):** Expo + TypeScript + NativeWind setup, `expo-secure-store` cookie-less auth, Profile & Consent, 3 Domain Dashboards, Deterministic Eligibility Checker, Saved Schemes, Bilingual AI Assistant, and Metasearch.
- **Exit Criteria:** Verified on a physical Android device via Expo Go and built into an installable `.apk` via Expo EAS Build.

### Phase 7: Security Audit, Full Evaluation & Free-Tier Production Deployment
**Goal:** Production-ready deployment on free tiers with automated backups and full test verification.
- End-to-end integration tests across Web, Mobile, and Backend.
- Full security audit (CSRF, refresh reuse detection, SSRF/redirect checks, rate limits, secret scan, RBAC/IDOR tests).
- Final RAG benchmark run on production corpus.
- Deploy: MongoDB Atlas M0 (`ap-south-1`, 2 of 3 Search/Vector indexes used, automated `mongodump` backup workflow) -> FastAPI Backend (Render / Railway / HF Spaces) -> Web (Vercel / Cloudflare Pages) -> Android `.apk` (Expo EAS).

---

## 2. Sequential vs. Parallel Workstreams & Multi-Agent Rules

- **Strictly Sequential:** Phase 0 scaffolding -> Phase 1 Auth/RBAC/Security -> Atlas Vector & BM25 index creation -> RAG threshold calibration.
- **Safe for Parallel Execution (2 Humans + AI Agents):**
  - Web UI (`apps/web`) **||** Backend modules (`backend/app/modules/*`) once `API_DESIGN.md` schemas are locked.
  - `rag/` **||** `metasearch/` (independent Python packages with separate tests).
  - Domain Dashboards (Scholarship, Agriculture, Welfare) **||** Marathi (`mr`) translations & verified seed data.
- **Multi-Agent Rule:** One feature branch and non-overlapping directory scope per agent; no PR merges without green linters (`ruff`/`tsc`) and tests (`pytest`/`vitest`).
