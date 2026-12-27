# System Architecture — CivicMind AI

## 1. Architectural Philosophy

CivicMind AI uses a **Modular Monolith** backend paired with unified Web and Android clients.

For a 2-person team on CPU-based local machines and free-tier cloud infrastructure, a modular monolith provides:
- **Strict module isolation** (`auth`, `profiles`, `schemes`, `rag`, `metasearch`, `cms`, `admin`) so teammates and AI agents can work in parallel without merge conflicts.
- **Low operational overhead** — one FastAPI container, one MongoDB Atlas database, optional lightweight Docker profiles for SearXNG and OCR.
- **Clear extraction path** — `rag` and `metasearch` communicate through Python service protocols, so either can be split into an independent service later if traffic demands it.

---

## 2. High-Level System Diagram

```mermaid
flowchart TB
    subgraph Clients["Client Applications (TypeScript)"]
        Web["Web App (React + Vite + Tailwind)"]
        Mobile["Android App (React Native + Expo)"]
        Shared["packages/shared (OpenAPI Types, Zod, i18n)"]
        Web -.-> Shared
        Mobile -.-> Shared
    end

    subgraph Backend["FastAPI Modular Monolith (Python + PyMongo Async)"]
        Gateway["API Gateway: CORS + JWT Auth + CSRF + RBAC + Tiered Rate Limiter"]
        AuthMod["Auth & Session Module (Refresh Rotation + Reuse Detection)"]
        ProfileMod["Citizen Profile & Privacy/Consent Module"]
        SchemeMod["Scheme Catalog & Deterministic Eligibility Engine"]
        RAGMod["Centralized RAG Module (Hybrid Retrieval + Citation Verifier)"]
        MetaMod["Independent Metasearch Module (Allowlist + Redirect Validator)"]
        CMSMod["Content Management & Source Verification Module"]
        AdminMod["Admin, Anonymized AI Telemetry & Audit Module"]

        Gateway --> AuthMod
        Gateway --> ProfileMod
        Gateway --> SchemeMod
        Gateway --> RAGMod
        Gateway --> MetaMod
        Gateway --> CMSMod
        Gateway --> AdminMod

        RAGMod -. "Calls for eligibility math" .-> SchemeMod
        RAGMod -. "Optional live fallback" .-> MetaMod
        CMSMod -. "Triggers verified ingestion" .-> RAGMod
    end

    subgraph DataAI["Data, Search & AI Layer"]
        Mongo["MongoDB Atlas M0 (PyMongo Async + 2 Search/Vector Indexes)"]
        Storage["Document Storage (Local Dev / Cloudflare R2)"]
        Embed["CPU-Friendly Multilingual Embeddings (e5-base)"]
        LLM["LLM Provider Adapter (Gemini Free / Groq / Ollama)"]
        Search["SearXNG (Docker) + Optional Brave/Tavily API"]
    end

    Web -->|HTTPS REST + Cookies + CSRF| Gateway
    Mobile -->|HTTPS REST + Bearer + Body Refresh| Gateway

    AuthMod --> Mongo
    ProfileMod --> Mongo
    SchemeMod --> Mongo
    AdminMod --> Mongo
    CMSMod --> Mongo
    CMSMod --> Storage

    RAGMod --> Mongo
    RAGMod --> Embed
    RAGMod --> LLM

    MetaMod --> Search
    MetaMod --> Mongo
```

---

## 3. Core Architectural Guarantees

### 3.1 Deterministic Eligibility vs. Generative AI (Strict Separation)
- **All eligibility decisions** (income thresholds, age limits, caste/category rules, Maharashtra domicile, education level, landholding acres) are evaluated **exclusively** by the **Deterministic Eligibility Engine** (`backend/app/modules/schemes/eligibility.py`) using structured JSON rules.
- **The LLM never computes eligibility or performs arithmetic.** When a citizen asks the AI Assistant *"Am I eligible for Scheme X?"*, the backend runs the deterministic rule engine first (using the citizen's consented profile or asking for missing fields) and hands the **computed structured verdict** to the LLM strictly to explain in simple English or Marathi.

### 3.2 Government Source Verification Architecture
A `.gov.in` or `.maharashtra.gov.in` domain suffix **never automatically marks information as verified**. Source trust is enforced in three layers:
1. **Curated Official-Domain Allowlist:** Exact approved hostnames (e.g., `mahadbt.maharashtra.gov.in`, `krishi.maharashtra.gov.in`, `myscheme.gov.in`) stored in `source_registry` and version-controlled config.
2. **Redirect & Transport Validation:** Before accepting or surfacing a URL as an official domain candidate, the validator enforces HTTPS, blocks private/internal IPs (SSRF protection), follows up to 3 redirects, and confirms the **final resolved hostname** is still on the official allowlist.
3. **Human Curator Verification & Freshness Tracking:** Only Content Managers or Admins can promote a scheme or document to `source_verification_status: "verified"`, recording `verified_by`, `last_verified_at`, and `next_review_due_at`. Expired items automatically transition to `stale` and display a freshness warning in the UI.

---

## 4. Security, Authentication & Access Control

### 4.1 Authentication & Refresh Token Rotation
- **Access Token:** Short-lived JWT (15 minutes), signed with HS256/RS256, kept in memory on Web and Android.
- **Refresh Token:** 7-day opaque random token stored **hashed (SHA-256)** in MongoDB `refresh_tokens` with a `token_family_id`.
- **Rotation + Reuse Detection:** Every `/api/v1/auth/refresh` call invalidates the used token and issues a new token in the same family. If an already-revoked token is presented again (indicating theft/replay), the server immediately revokes **all tokens in that family** and forces re-authentication.

### 4.2 CSRF Protection (Web Cookie Auth vs. Mobile Auth)
- **Web Clients:** Store the refresh token in an `HttpOnly`, `Secure`, `SameSite=Lax` cookie. To prevent Cross-Site Request Forgery on cookie-authenticated endpoints (`/api/v1/auth/refresh`, `/api/v1/auth/logout`):
  1. **Double-Submit Cookie Pattern:** Login sets a non-HttpOnly `csrf_token` cookie; the Web client must echo its value in the `X-CSRF-Token` request header.
  2. **Origin / Referer Verification:** Middleware verifies that `Origin` (or `Referer`) matches the configured allowed Web origins.
- **Mobile Clients (Android):** Send `X-Client-Type: mobile` and store/send refresh tokens via `expo-secure-store` in the HTTPS JSON request body (no cookies used, eliminating CSRF surface).

### 4.3 Tiered Rate Limiting
Enforced via `SlowAPI` (in-memory for single-instance MVP; Redis backend when scaling):
- `POST /api/v1/auth/login` & `/register`: **5 requests / minute per IP** + temporary account lockout after 5 consecutive failed logins.
- `POST /api/v1/auth/refresh`: **10 requests / minute per IP**.
- `POST /api/v1/ai/chat`: **15 requests / minute per authenticated user**.
- `POST /api/v1/metasearch/query`: **10 requests / minute per authenticated user** (3 / min anonymous).
- `POST /api/v1/cms/documents/upload`: **10 requests / minute per content manager**.

### 4.4 RBAC & Least-Privilege Admin Permissions
- **Object-Level Authorization (IDOR Prevention):** Every citizen endpoint (`profile`, `saved_schemes`, `chat_sessions`) explicitly filters by `user_id == current_user.id`.
- **Admin Safeguards:**
  - Admins cannot demote or deactivate the **last active admin** in the system.
  - Sensitive admin actions (role changes, account suspension, allowlist modifications) require an explicit `reason` field and write an immutable record to `audit_logs`.
  - **Privacy Boundary:** Admins can inspect aggregate analytics and **PII-redacted** AI quality logs (query text with personal identifiers stripped, latency, abstention flags, feedback), but cannot browse private citizen profile records or private chat transcripts linked to a citizen's identity.

---

## 5. User Privacy, Consent & Data Rights (DPDP Act 2023 Aligned)

Because eligibility profiles include sensitive socio-economic attributes (caste category, family income, disability, BPL status):
1. **Strict Data Minimization:** Never collect Aadhaar numbers, PAN, ration card numbers, or bank details.
2. **Granular Explicit Consent:** Stored with timestamps and policy version in `citizen_profiles.consent`:
   - `profile_storage_consent` (required before saving sensitive eligibility attributes).
   - `ai_context_consent` (optional, default `false` — citizen explicitly opts in to let the AI Assistant read non-identifying eligibility attributes).
3. **Encryption & Log Redaction:** Sensitive profile fields (`category`, `annual_family_income`, `has_disability`, `is_bpl`) are protected at rest (TLS in transit + MongoDB Atlas encryption at rest + optional application-level Fernet encryption for sensitive fields via `PROFILE_ENCRYPTION_KEY`). Application and AI logs strip all PII/profile values.
4. **Right to Export & Right to Deletion:**
   - `GET /api/v1/users/me/export` exports the citizen's account, profile, saved schemes, and chat history as JSON.
   - `DELETE /api/v1/users/me` (requires password confirmation) permanently cascade-deletes `users`, `citizen_profiles`, `refresh_tokens`, `saved_schemes`, `chat_sessions`, and `chat_messages`.

---

## 6. CPU-Compatible Local Development & Affordability

- Developers on standard **8 GB RAM CPU-only laptops** can run the full stack without a GPU:
  - Core profile (`docker compose up`): `mongodb-atlas-local` + `backend` + `web`.
  - Optional profiles: `--profile search` (adds SearXNG; otherwise use Brave/Tavily free tier or mock provider), `--profile ocr` (adds Tesseract OCR for scanned PDFs).
  - Default LLM in dev: **Gemini Free Tier** or **Groq Free Tier** (0 local RAM); local Ollama is optional.
  - Default Embeddings in dev: `intfloat/multilingual-e5-base` (CPU ONNX/PyTorch, ~1 GB RAM).
