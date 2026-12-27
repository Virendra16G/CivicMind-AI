# Technology Stack — CivicMind AI

This document defines the final technology stack for **CivicMind AI**, optimized for a **2-person learning team**, **\$0/month free-tier operation**, and **smooth CPU-only local development**.

---

## 1. Frontend Web (`apps/web`)

| Category | Technology | Why We Chose It |
| :--- | :--- | :--- |
| **Framework** | **React 19 + TypeScript** | Industry standard, strong type safety catches bugs early, and skills transfer directly to the Android app. |
| **Build Tool** | **Vite** | Instant dev server startup and fast builds with minimal configuration. |
| **Styling** | **Tailwind CSS + shadcn/ui** | Utility-first CSS paired with accessible, customizable Radix-based primitives for a clean, non-generic government-tech interface. |
| **Routing** | **React Router v7** | Clean routing with role-protected routes (`citizen`, `content_manager`, `admin`). |
| **Server State / API** | **TanStack Query (React Query)** | Automatic caching, loading/error states, retries, and background refetching. |
| **Client State** | **Zustand** | Lightweight state store for auth session metadata and language toggle (`en`/`mr`). |
| **Forms & Validation** | **React Hook Form + Zod** | Performant forms with schema validation shared across Web and Android. |
| **Bilingual Support** | **react-i18next** | English (`en`) and Marathi (`mr`) UI localization using JSON namespaces. |

---

## 2. Mobile App — Android (`apps/mobile`)

### Recommendation: **React Native with Expo (TypeScript)**

**Why React Native + Expo instead of Native Kotlin or Flutter?**
1. **Maximum Skill Reuse:** Team Member 1 already uses React + TypeScript for the Web app. React Native reuses the same hooks, TanStack Query, Zustand, and Zod validation schemas.
2. **Shared Package (`packages/shared`):** OpenAPI-generated TypeScript types, Zod schemas, and English/Marathi translation keys are shared between Web and Android.
3. **Zero Local Gradle Friction:** Expo Go enables instant testing on a physical Android phone; **Expo EAS Build** compiles production `.apk`/`.aab` files in the cloud on its free tier (30 Android builds/month).

| Mobile Library | Purpose |
| :--- | :--- |
| **Expo SDK (Managed Workflow)** | Build tooling, secure storage, notifications, and OTA updates |
| **Expo Router** | File-based navigation consistent with web mental models |
| **NativeWind** | Tailwind CSS classes in React Native for consistent styling |
| **Expo SecureStore** | Stores JWT refresh tokens securely in Android Keystore |
| **TanStack Query + Fetch/Axios** | Shared API layer with the FastAPI backend |

---

## 3. Backend API (`backend`)

| Category | Technology | Why We Chose It |
| :--- | :--- | :--- |
| **Language** | **Python 3.11+** | Unified language for REST APIs, deterministic eligibility logic, and AI/RAG pipelines. |
| **Framework** | **FastAPI** | Async, high-performance, automatic OpenAPI/Swagger docs (`/docs`). |
| **Validation** | **Pydantic v2** | Strict request/response schemas that generate OpenAPI types for Web & Mobile. |
| **MongoDB Driver** | **PyMongo Async (`pymongo.AsyncMongoClient`, PyMongo ≥ 4.13)** | Official native async MongoDB driver that replaces the deprecated `Motor` library. Faster, actively maintained, and supports full MongoDB aggregation & Atlas Search pipelines cleanly. |
| **Authentication & Security** | **PyJWT + Passlib (`bcrypt`) + `cryptography` (Fernet)** | Short-lived JWT access tokens, rotating refresh tokens with reuse detection, CSRF double-submit protection for Web cookies, and optional field-level encryption for sensitive profile attributes. |
| **Rate Limiting & Logging** | **SlowAPI + Structlog** | Per-IP and per-user rate limits with PII-redacted structured JSON logs. |

---

## 4. Database & Vector Search

| Category | Technology | Why We Chose It & Free-Tier Awareness |
| :--- | :--- | :--- |
| **Primary Database** | **MongoDB Atlas (M0 Free Tier)** | Flexible document model fits bilingual scheme content and structured eligibility rules. Deployed in Mumbai (`ap-south-1`) for low latency in Maharashtra. |
| **Vector & Full-Text Search** | **MongoDB Atlas Vector Search + Atlas Search** | Keeps operational data, BM25 keyword search, and vector embeddings in **one database** with zero cross-DB sync overhead. |
| **Atlas M0 Constraints (Critical)** | **512 MB storage; max 3 combined Search/Vector Search indexes; 500 max connections; shared CPU/RAM; no automated backups** | We strictly budget only **2 Atlas Search/Vector indexes** (`vector_index_chunks` + `bm25_index_chunks`), keep raw PDFs out of MongoDB, and run scheduled `mongodump` backups. See [DATABASE_DESIGN.md](DATABASE_DESIGN.md) for full mitigation details. |
| **Local Development** | **Docker (`mongodb/mongodb-atlas-local`)** | Official local MongoDB image supporting Atlas Vector Search and Full-Text Search on a standard CPU laptop. |
| **Scale-Out Vector Fallback** | **Qdrant (Local Docker / Cloud 1 GB Free)** | Behind a `VectorStoreRepository` interface so vectors can move to Qdrant later without changing RAG business logic. |

---

## 5. AI, RAG & Document Processing (CPU-Compatible & Affordable)

| Category | Technology | Why We Chose It (CPU & Cost Friendly) |
| :--- | :--- | :--- |
| **RAG Orchestration** | **Modular Python + `langchain-text-splitters` / `langchain-core`** | Keeps retrieval, confidence gating, and deterministic citation checks explicit and easy to debug. |
| **PDF & HTML Extraction** | **PyMuPDF (`fitz`) + `pdfplumber` + `trafilatura`** | Lightweight, pure-CPU extractors; `pdfplumber` handles tables in scholarship/subsidy circulars cleanly. |
| **OCR Fallback (Scanned Marathi GRs)** | **Tesseract OCR (`pytesseract`, `mar+eng` packs)** | Free, open-source, CPU-based OCR triggered **only** when a PDF is detected as scanned (optional Docker profile so everyday devs don't carry OCR overhead). |
| **Embeddings (CPU-Friendly Bilingual)** | **MVP Default: `intfloat/multilingual-e5-base` (768-dim, ONNX/CPU)**<br>*Low-RAM laptop alternative:* `intfloat/multilingual-e5-small` (384-dim)<br>*Optional GPU/Prod upgrade:* `BAAI/bge-m3` (1024-dim) | Runs smoothly on a standard CPU laptop (~50–150 ms/query) with strong Marathi (Devanagari) + English cross-lingual retrieval. **Important:** One fixed embedding model and dimension is locked per environment to keep vector indexes consistent. |
| **Reranking** | **Reciprocal Rank Fusion (RRF) by default** (`ENABLE_RERANKER=false`) | RRF requires **zero extra RAM/GPU** and works great on CPU. Cross-encoder reranking (`BAAI/bge-reranker-v2-m3`) is strictly an optional feature flag for higher-RAM deployments. |
| **LLM (Answer Generation)** | **Provider-Agnostic `LLMProvider`:**<br>1. Google Gemini Free Tier (`gemini-2.5-flash`) — *recommended for low-RAM laptops*<br>2. Groq Free Tier (`llama-3.3-70b-versatile`)<br>3. Ollama (local `qwen2.5:3b` / `qwen2.5:7b` if ≥ 16 GB RAM) | \$0 cost during development and MVP. Cloud free tiers avoid needing a local GPU or 16 GB+ RAM; Ollama remains available for offline testing. |

---

## 6. Metasearch Engine

| Category | Technology | Why We Chose It |
| :--- | :--- | :--- |
| **Primary Aggregator** | **SearXNG (Self-Hosted Docker, optional profile)** | Free, open-source metasearch without ToS-violating scraping or per-query billing. |
| **Secondary Free-Tier APIs** | **Brave Search API** (2,000 queries/mo free) or **Tavily** (1,000 queries/mo free) | Works cleanly on laptops or cloud hosts where running a separate SearXNG container is impractical. |
| **HTTP & Redirect Safety** | **`httpx` (Async) + Allowlist Redirect Validator** | Enforces strict 4-second timeouts, max 3 redirect hops, HTTPS-only checks, and SSRF IP blocking. |

---

## 7. DevOps, Quality & Testing

| Category | Technology | Purpose |
| :--- | :--- | :--- |
| **Containerization** | **Docker & Docker Compose (with Profiles)** | `docker compose up` starts core services (`mongodb-atlas-local`, `backend`, `web`); optional profiles (`--profile search`, `--profile ocr`) keep RAM usage low on developer laptops. |
| **API Contract Sync** | **`openapi-typescript`** | Auto-generates TypeScript interfaces from FastAPI's `/openapi.json` into `packages/shared`. |
| **Testing** | **`pytest` + `pytest-asyncio` + `httpx` (Backend)**<br>**Vitest + RTL (Web) / Jest (Mobile)** | Automated unit, integration, eligibility rule, security, and RAG benchmark evaluation tests. |
| **Linting & Formatting** | **Ruff (Python) + ESLint & Prettier (TS)** | Consistent formatting and static checks enforced in GitHub Actions CI. |
