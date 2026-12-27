# REST API Design — CivicMind AI

Both the **Web Application** (`apps/web`) and the **Android Mobile Application** (`apps/mobile`) communicate exclusively with this FastAPI REST API (`/api/v1/*`).

---

## 1. API Conventions & Contract Sync

- **Base URL:** `/api/v1`
- **Interactive Docs:** Auto-generated at `/docs` (Swagger UI) and `/openapi.json`.
- **Contract-First Sync:** Running `npm run gen:api-types` in `packages/shared` regenerates TypeScript interfaces from FastAPI's `/openapi.json`.
- **Language Selection:** Clients pass `Accept-Language: en` or `mr` (or `?lang=mr`).
- **Standard Pagination:** `{ "items": [], "total": 42, "page": 1, "page_size": 20, "total_pages": 3 }`.
- **Standard Error Envelope:**
```json
{
  "error": {
    "code": "SCHEME_NOT_FOUND",
    "message": "The requested scheme does not exist or is not yet published.",
    "request_id": "req_9f8e7d6c5b"
  }
}
```

---

## 2. Authentication, CSRF & Rate-Limiting Contract

| Mechanism | Web Client (`apps/web`) | Mobile Client (`apps/mobile`) |
| :--- | :--- | :--- |
| **Access Token** | `Authorization: Bearer <jwt>` (15 min TTL, in-memory) | `Authorization: Bearer <jwt>` (15 min TTL, in-memory) |
| **Refresh Token** | `HttpOnly; Secure; SameSite=Lax` cookie (`refresh_token`, 7d TTL) | JSON body + `expo-secure-store` (with `X-Client-Type: mobile`) |
| **CSRF Protection** | Required on `/auth/refresh` & `/auth/logout`: Double-Submit `X-CSRF-Token` header matching readable `csrf_token` cookie + `Origin` validation | Not applicable (cookie-less auth) |
| **Rotation & Reuse** | Rotating token per refresh; replayed revoked token revokes entire `token_family_id` | Same |

### Rate Limits (SlowAPI)
- Auth (`/login`, `/register`): **5 req/min per IP** (+ temporary lockout after 5 failed logins).
- Auth (`/refresh`): **10 req/min per IP**.
- AI Chat (`/ai/chat`): **15 req/min per user**.
- Metasearch (`/metasearch/query`): **10 req/min per user** (3 req/min public).
- CMS Document Upload: **10 req/min per content manager**.

---

## 3. Role-Based Access Control (RBAC) Matrix

| Endpoint Group | Public | `citizen` | `content_manager` | `admin` |
| :--- | :---: | :---: | :---: | :---: |
| Health & Verified Public Schemes | Yes | Yes | Yes | Yes |
| Auth (Register, Login, Refresh, Logout) | Yes | Yes | Yes | Yes |
| Own Profile, Consent, Export, Delete Account, Saved Schemes | No | Own Only | Own Only | Own Only |
| AI RAG Assistant & Metasearch | Limited* | Yes | Yes | Yes |
| CMS (Schemes, Documents, Verification, Suggested Sources) | No | No | Yes | Yes |
| Admin (Users, Roles, Source Allowlist, Anonymized AI Telemetry, Audit Logs) | No | No | No | Yes |

*\*Object-level ownership (`user_id == current_user.id`) is strictly enforced on all citizen resources. Admins cannot inspect private citizen profiles or private chat transcripts linked to a citizen's identity.*

---

## 4. Endpoint Catalog

### 4.1 System & Health
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Verifies FastAPI readiness, MongoDB (`AsyncMongoClient` ping), LLM provider config, and SearXNG reachability. |

### 4.2 Authentication (`/api/v1/auth`)
| Method | Endpoint | Auth / Security | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public (5/min) | Register a citizen account (`email`, `password`, `full_name`, `preferred_language`). |
| `POST` | `/api/v1/auth/login` | Public (5/min) | Issues access token + refresh token (cookie + `csrf_token` for Web; JSON body for Mobile). |
| `POST` | `/api/v1/auth/refresh` | Refresh + CSRF (Web) | Rotates refresh token; detects token reuse and revokes token family on replay. |
| `POST` | `/api/v1/auth/logout` | Auth + CSRF (Web) | Revokes current refresh token family and clears cookies. |
| `POST` | `/api/v1/auth/logout-all` | Auth + CSRF (Web) | Revokes all active refresh token families across all devices for the current user. |
| `POST` | `/api/v1/auth/verify-email` | Public (rate-limited) | Consumes a single-use expiring email verification token. |
| `POST` | `/api/v1/auth/resend-verification` | Public (rate-limited) | Re-issues a single-use verification link (non-enumerating). |
| `POST` | `/api/v1/auth/forgot-password` | Public (rate-limited) | Sends a single-use expiring password reset link (non-enumerating). |
| `POST` | `/api/v1/auth/reset-password` | Public (rate-limited) | Resets password and revokes all active refresh sessions. |
| `GET` | `/api/v1/auth/me` | Authenticated | Returns current user's ID, role, email, and language preference. |

### 4.3 User Privacy, Profile & Account Rights (`/api/v1/users/me`, `/api/v1/profile`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/profile` | Own User | Fetch citizen eligibility profile and current consent flags. |
| `PUT` | `/api/v1/profile` | Own User | Create/update profile (requires `consent.profile_storage_consent: true` to save sensitive fields). |
| `PATCH` | `/api/v1/profile/consent` | Own User | Grant or withdraw `profile_storage_consent` or `ai_context_consent` at any time. |
| `PATCH` | `/api/v1/profile/language` | Own User | Switch preferred language (`en` / `mr`). |
| `GET` | `/api/v1/users/me/export` | Own User | Download all personal data (account, profile, saved schemes, chat history) as JSON. |
| `DELETE` | `/api/v1/users/me` | Own User + Password | Permanently cascade-delete account, profile, tokens, saved schemes, and chat history. |

### 4.4 Schemes & Deterministic Eligibility (`/api/v1/schemes`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/schemes` | Public | Filter published schemes (`domain`, `sub_category`, `state_code`, `category`, `education_level`, `max_income`, `farmer_only`, `q`, `include_samples`, `sort_by`, `sort_order`, `page`, `page_size`). |
| `GET` | `/api/v1/cms/schemes` | `content_manager` / `admin` | List schemes across all lifecycle statuses (`draft`, `pending_review`, `published`, `archived`). |
| `GET` | `/api/v1/schemes/recommendations` | Authenticated | Non-AI deterministic profile-matched scheme recommendations ranked by rule match score. |
| `GET` | `/api/v1/schemes/{slug_or_id}` | Public | Full bilingual scheme details, `status`, `data_origin`, `is_expired`, `last_verified_at`, required documents, and official URL. |
| `POST` | `/api/v1/schemes/{id}/check-eligibility` | Public / Auth | **Pure deterministic rule evaluation** using saved profile or ad-hoc form inputs (preliminary indication only, not official approval). |
| `POST` / `PUT` | `/api/v1/schemes`, `/api/v1/schemes/{id}` | `content_manager` / `admin` | Create or edit scheme records (Content Managers cannot publish/archive directly; audited in `audit_logs`). |
| `POST` | `/api/v1/schemes/{id}/submit-review` | `content_manager` / `admin` | Move scheme to `pending_review` with audit reason. |
| `POST` | `/api/v1/schemes/{id}/publish` | `admin` | Approve and publish scheme (`status: "published"`, sets `last_verified_at`, audited). |
| `POST` | `/api/v1/schemes/{id}/archive` | `admin` | Archive scheme (`status: "archived"`, hidden from citizens, audited). |
| `DELETE` | `/api/v1/schemes/{id}` | `admin` | Permanently delete scheme and clean up bookmarks/views (audited). |
| `GET` / `POST` | `/api/v1/recently-viewed`, `/api/v1/recently-viewed/{scheme_id}` | Own User | Persist and retrieve recently viewed schemes across Web & Mobile. |

**Sample Deterministic Eligibility Response:**
```json
{
  "scheme_id": "665f...",
  "evaluated_by": "deterministic_rule_engine_v1",
  "eligible": false,
  "match_score": 75,
  "checks": [
    { "rule": "state_domicile", "passed": true, "message": "Maharashtra domicile verified." },
    { "rule": "category", "passed": true, "message": "OBC category matches." },
    { "rule": "annual_income", "passed": false, "message": "Income ₹2,50,000 exceeds maximum limit of ₹1,50,000." }
  ],
  "missing_profile_fields": []
}
```

### 4.5 Saved Schemes (`/api/v1/saved-schemes`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/saved-schemes` | Own User | List bookmarked schemes, notes, status, and deadline reminders. |
| `POST` | `/api/v1/saved-schemes` | Own User | Bookmark a scheme. |
| `PATCH` | `/api/v1/saved-schemes/{scheme_id}` | Own User | Update status (`saved`, `in_progress`, `applied`), notes, or reminder date. |
| `DELETE` | `/api/v1/saved-schemes/{scheme_id}` | Own User | Remove bookmark. |

### 4.6 Centralized RAG AI Assistant (`/api/v1/ai`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/ai/chat` | Auth (15/min) | Ask a bilingual question (`query`, `domain`, `language`, optional `session_id`, `scheme_id`, `use_profile_context`). Uses deterministic engine for eligibility + hybrid RAG for document Q&A. |
| `GET` | `/api/v1/ai/sessions` | Own User | List own chat sessions. |
| `GET` | `/api/v1/ai/sessions/{session_id}` | Own User | Retrieve session messages and verified citations. |
| `DELETE` | `/api/v1/ai/sessions/{session_id}` | Own User | Delete a chat session and its messages. |
| `POST` | `/api/v1/ai/messages/{message_id}/feedback` | Own User | Submit `helpful` / `not_helpful` feedback (stored anonymized in `ai_telemetry_logs`). |

### 4.7 Independent Metasearch (`/api/v1/metasearch`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/metasearch/query` | Public (3/min) / Auth (10/min) | Returns separated `official_results` (with `source_verification_status`, `resolved_url`, `last_verified_at`) and `general_results` (`unverified_web`). |
| `POST` | `/api/v1/metasearch/suggest-source` | Authenticated | Suggest an allowlisted official URL for Content Manager review & RAG ingestion. |

### 4.8 Content Management (`/api/v1/cms`) — `content_manager` & `admin`
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET/POST/PUT` | `/api/v1/cms/schemes`, `/api/v1/cms/schemes/{id}` | Manage bilingual schemes across all verification statuses. |
| `PATCH` | `/api/v1/cms/schemes/{id}/verify` | Validate official URL (allowlist + redirects) and set `source_verification_status: "verified"` with `last_verified_at` & `next_review_due_at`. |
| `POST` | `/api/v1/cms/documents/upload` | Upload official PDF/HTML (`multipart/form-data`, max 20 MB, MIME check, SHA-256 dedup). |
| `POST` | `/api/v1/cms/documents/{id}/verify-and-ingest` | Mark document `verified` and trigger extraction, chunking, and vector indexing. |
| `GET/DELETE` | `/api/v1/cms/documents`, `/api/v1/cms/documents/{id}` | View ingestion status or delete document + cascade-delete its chunks. |
| `GET` | `/api/v1/cms/suggested-sources` | Review citizen/admin-suggested URLs from Metasearch. |

### 4.9 Administration (`/api/v1/admin`) — `admin` only
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/admin/users` | Paginated user directory (non-sensitive fields only: name, email, role, status). |
| `PATCH` | `/api/v1/admin/users/{id}/role` | Change role (requires `reason`; blocks demoting the last active admin; writes `audit_logs`). |
| `PATCH` | `/api/v1/admin/users/{id}/status` | Activate/suspend account (requires `reason`; blocks suspending the last active admin). |
| `GET/POST/PATCH` | `/api/v1/admin/source-registry` | Manage the curated official-domain allowlist (`source_registry`), audited in `audit_logs`. |
| `GET` | `/api/v1/admin/analytics/overview` | Platform KPIs (users, verified vs. stale schemes, chunk storage usage vs. 512 MB M0 cap, RAG abstention rate). |
| `GET` | `/api/v1/admin/ai-telemetry` | View **PII-redacted** AI quality logs (scores, abstentions, feedback, latency) to identify knowledge gaps. |
| `GET` | `/api/v1/admin/audit-logs` | View immutable CMS & Admin audit trail. |
