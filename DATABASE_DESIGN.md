# MongoDB Database Design — CivicMind AI

## 1. Driver & Atlas M0 Free-Tier Architecture

- **Driver:** **PyMongo Async (`pymongo.AsyncMongoClient`, PyMongo ≥ 4.13)** — replaces the deprecated `Motor` library. All database access goes through async repository classes in `backend/app/db/repositories/`.
- **Single Unified Database:** MongoDB Atlas M0 (Mumbai `ap-south-1`) stores operational collections and RAG vector chunks (`document_chunks`).

### Critical MongoDB Atlas M0 Free-Tier Limitations & Mitigations

| Atlas M0 Limit | Exact Constraint | CivicMind AI Mitigation |
| :--- | :--- | :--- |
| **Search + Vector Index Limit** | **Maximum 3 combined Atlas Search + Atlas Vector Search indexes per M0 cluster** | We strictly use only **2 Atlas indexes** on `document_chunks` (`vector_index_chunks` + `bm25_index_chunks`), leaving 1 index as headroom. Catalog search on `schemes` uses standard MongoDB `$text` + compound indexes (which do NOT count against the 3-index Atlas Search limit). |
| **Storage Quota** | **512 MB total** | Never store raw PDF binaries in MongoDB (keep PDFs on local disk / Cloudflare R2). Store only cleaned text chunks + 768-dim float32 embeddings (~3 KB per vector -> ~50,000 chunks fit in ~180 MB, leaving > 300 MB for operational data). |
| **Connections & Compute** | **500 max connections; shared CPU/RAM** | Configure `AsyncMongoClient(maxPoolSize=20, minPoolSize=2)` per FastAPI worker. |
| **Automated Backups** | **Not included on M0** | Run a weekly GitHub Actions / cron `mongodump` backup of curated collections (`schemes`, `source_registry`, `documents`) to encrypted storage. |
| **Local Dev Parity** | Local MongoDB Community lacks `$vectorSearch` | Use the official `mongodb/mongodb-atlas-local` Docker image locally so Atlas Vector Search and Atlas Search work identically on developer laptops. |

---

## 2. Entity Relationship Overview

```mermaid
erDiagram
    users ||--o| citizen_profiles : has
    users ||--o{ refresh_tokens : owns
    users ||--o{ saved_schemes : saves
    users ||--o{ chat_sessions : starts
    users ||--o{ audit_logs : performs

    source_registry ||--o{ documents : governs
    schemes ||--o{ saved_schemes : bookmarked_in
    schemes ||--o{ documents : backed_by
    documents ||--o{ document_chunks : split_into

    chat_sessions ||--o{ chat_messages : contains
```

---

## 3. Collection Schemas

### 3.1 `users`
```json
{
  "_id": "ObjectId",
  "email": "citizen@example.com",
  "password_hash": "$2b$12$...",
  "full_name": "Aarav Patil",
  "role": "citizen",
  "preferred_language": "mr",
  "is_active": true,
  "is_verified": false,
  "failed_login_attempts": 0,
  "locked_until": "ISODate or null",
  "created_at": "ISODate",
  "updated_at": "ISODate",
  "last_login_at": "ISODate"
}
```
- **Allowed `role`:** `"citizen"`, `"content_manager"`, `"admin"`.
- **Indexes:** `{ "email": 1 }` (Unique), `{ "role": 1, "is_active": 1 }`.

### 3.2 `refresh_tokens`
Supports refresh token rotation and stolen-token reuse detection via `token_family_id`.
```json
{
  "_id": "ObjectId",
  "user_id": "ObjectId",
  "token_family_id": "uuid-v4",
  "token_hash": "sha256_hex",
  "client_type": "web",
  "device_info": "Chrome Web / Android Expo",
  "revoked": false,
  "replaced_by_hash": "sha256_hex or null",
  "expires_at": "ISODate",
  "created_at": "ISODate"
}
```
- **Indexes:**
  - `{ "token_hash": 1 }` (Unique)
  - `{ "token_family_id": 1 }`
  - `{ "user_id": 1 }`
  - `{ "expires_at": 1 }` (TTL index: `expireAfterSeconds: 0`)

### 3.3 `citizen_profiles`
Stores privacy-minimized eligibility attributes and explicit DPDP-aligned user consent.
```json
{
  "_id": "ObjectId",
  "user_id": "ObjectId",
  "state_code": "MH",
  "district": "Pune",
  "taluka": "Haveli",
  "area_type": "rural",
  "age": 20,
  "gender": "female",
  "category": "OBC",
  "annual_family_income": 250000,
  "education_level": "undergraduate",
  "stream": "engineering",
  "occupation": "student",
  "is_farmer": false,
  "land_holding_acres": 0.0,
  "has_disability": false,
  "is_bpl": false,
  "is_domicile_maharashtra": true,
  "consent": {
    "policy_version": "1.0",
    "profile_storage_consent": true,
    "profile_storage_consented_at": "ISODate",
    "ai_context_consent": false,
    "ai_context_consented_at": "ISODate or null"
  },
  "updated_at": "ISODate"
}
```
- **Privacy Note:** Sensitive attributes (`category`, `annual_family_income`, `has_disability`, `is_bpl`) are only persisted when `consent.profile_storage_consent == true`, never logged, and support optional app-layer Fernet encryption before storage. Aadhaar/PAN/bank fields are strictly prohibited.
- **Indexes:** `{ "user_id": 1 }` (Unique), `{ "state_code": 1, "district": 1 }`.

### 3.4 `source_registry` (Official-Domain Allowlist & Trust Registry)
Governs which official hostnames are allowlisted for Metasearch and CMS ingestion. Domain suffix alone is **never** sufficient to mark content as verified.
```json
{
  "_id": "ObjectId",
  "hostname": "mahadbt.maharashtra.gov.in",
  "organization_name": "Directorate of Information Technology, Govt. of Maharashtra",
  "jurisdiction": "MH",
  "domains": ["scholarship", "agriculture", "welfare"],
  "trust_tier": "tier_1_official",
  "is_active": true,
  "added_by": "ObjectId",
  "last_verified_at": "ISODate",
  "notes": "Primary Maharashtra DBT scholarship and farmer portal",
  "created_at": "ISODate"
}
```
- **Indexes:** `{ "hostname": 1 }` (Unique), `{ "is_active": 1, "jurisdiction": 1 }`.

### 3.5 `schemes`
Verified, structured catalog powering all 3 domains and **deterministic eligibility evaluation**.
```json
{
  "_id": "ObjectId",
  "slug": "mahadbt-post-matric-obc-scholarship",
  "domain": "scholarship",
  "sub_category": "post_matric",
  "level": "state",
  "state_code": "MH",
  "department": {
    "en": "OBC, SEBC, VJNT & SBC Welfare Department, Maharashtra",
    "mr": "इतर मागास बहुजन कल्याण विभाग, महाराष्ट्र"
  },
  "title": {
    "en": "Post Matric Scholarship to OBC Students",
    "mr": "इतर मागासवर्गीय विद्यार्थ्यांसाठी मॅट्रिकोत्तर शिष्यवृत्ती"
  },
  "summary": { "en": "...", "mr": "..." },
  "benefits": { "en": ["..."], "mr": ["..."] },
  "eligibility_rules": {
    "rule_schema_version": 1,
    "state_codes": ["MH"],
    "domicile_required": true,
    "min_age": 15,
    "max_age": null,
    "genders": ["male", "female", "other"],
    "categories": ["OBC"],
    "max_annual_income": 150000,
    "education_levels": ["diploma", "undergraduate", "postgraduate"],
    "farmer_only": false,
    "max_land_acres": null,
    "disability_required": false,
    "bpl_required": false,
    "custom_conditions": {
      "en": ["Minimum 75% attendance required in the current academic year."],
      "mr": ["चालू शैक्षणिक वर्षात किमान ७५% उपस्थिती आवश्यक आहे."]
    }
  },
  "required_documents": [
    { "name": { "en": "Income Certificate (Tehsildar)", "mr": "उत्पन्नाचा दाखला (तहसीलदार)" }, "mandatory": true }
  ],
  "application_process": { "en": ["..."], "mr": ["..."] },
  "official_url": "https://mahadbt.maharashtra.gov.in/",
  "resolved_url": "https://mahadbt.maharashtra.gov.in/",
  "deadline": "ISODate or null",
  "is_rolling_deadline": false,
  "tags": ["mahadbt", "obc", "tuition", "college"],
  "source_document_ids": ["ObjectId"],
  "source_verification_status": "verified",
  "verified_by": "ObjectId",
  "last_verified_at": "ISODate",
  "next_review_due_at": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```
- **Editorial Workflow `status`:** `"draft"`, `"pending_review"`, `"published"`, `"archived"`.
- **Source Distinction:** `is_sample_record` (`true` for dev sample records, `false` for verified official records) + `source_verification_status` + `last_verified_at`.
- **Standard MongoDB Indexes (does NOT consume Atlas Search index quota):**
  - `{ "slug": 1 }` (Unique)
  - `{ "domain": 1, "status": 1, "state_code": 1, "is_sample_record": 1 }`
  - `{ "domain": 1, "sub_category": 1, "status": 1 }`
  - `{ "status": 1, "updated_at": -1 }`
  - `{ "deadline": 1 }`
  - Standard MongoDB `$text` index on `title.en`, `title.mr`, `summary.en`, `summary.mr`, `tags`

### 3.6 `saved_schemes` & `recently_viewed_schemes`
```json
// saved_schemes
{
  "_id": "ObjectId",
  "user_id": "ObjectId",
  "scheme_id": "ObjectId",
  "status": "saved",
  "notes": "Renew income certificate before March",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}

// recently_viewed_schemes
{
  "_id": "ObjectId",
  "user_id": "ObjectId",
  "scheme_id": "ObjectId",
  "viewed_at": "ISODate"
}
```
- **Indexes:** `saved_schemes`: `{ "user_id": 1, "scheme_id": 1 }` (Unique), `{ "user_id": 1, "updated_at": -1 }`; `recently_viewed_schemes`: `{ "user_id": 1, "scheme_id": 1 }` (Unique), `{ "user_id": 1, "viewed_at": -1 }`.

### 3.7 `documents`
```json
{
  "_id": "ObjectId",
  "title": "MahaDBT OBC Scholarship GR 2024",
  "domain": "scholarship",
  "state_code": "MH",
  "language": "mr",
  "scheme_id": "ObjectId or null",
  "source_type": "pdf",
  "source_url": "https://mahadbt.maharashtra.gov.in/...",
  "resolved_url": "https://mahadbt.maharashtra.gov.in/...",
  "source_hostname": "mahadbt.maharashtra.gov.in",
  "storage_path": "uploads/scholarship/gr_obc_2024.pdf",
  "sha256": "e3b0c44298fc...",
  "effective_date": "ISODate or null",
  "ingestion_status": "indexed",
  "error_message": null,
  "chunk_count": 42,
  "source_verification_status": "verified",
  "uploaded_by": "ObjectId",
  "verified_by": "ObjectId",
  "last_verified_at": "ISODate",
  "next_review_due_at": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```
- **Indexes:** `{ "sha256": 1 }` (Unique), `{ "domain": 1, "state_code": 1, "source_verification_status": 1, "ingestion_status": 1 }`.

### 3.8 `document_chunks`
```json
{
  "_id": "ObjectId",
  "document_id": "ObjectId",
  "scheme_id": "ObjectId or null",
  "domain": "scholarship",
  "state_code": "MH",
  "language": "mr",
  "source_verification_status": "verified",
  "last_verified_at": "ISODate",
  "chunk_index": 3,
  "text": "इतर मागासवर्गीय विद्यार्थ्यांसाठी वार्षिक कौटुंबिक उत्पन्न मर्यादा...",
  "metadata": {
    "document_title": "MahaDBT OBC Scholarship GR 2024",
    "source_url": "https://mahadbt.maharashtra.gov.in/...",
    "page_number": 2,
    "section_title": "Eligibility Criteria",
    "effective_date": "2024-06-01"
  },
  "embedding": [0.0123, -0.0456, "... 768 floats (multilingual-e5-base) ..."],
  "created_at": "ISODate"
}
```
- **Standard Indexes:** `{ "document_id": 1, "chunk_index": 1 }` (Unique), `{ "domain": 1, "state_code": 1, "source_verification_status": 1 }`.

- **Atlas Index #1 of 3 — Vector Search (`vector_index_chunks`):**
```json
{
  "fields": [
    {
      "type": "vector",
      "path": "embedding",
      "numDimensions": 768,
      "similarity": "cosine"
    },
    { "type": "filter", "path": "domain" },
    { "type": "filter", "path": "state_code" },
    { "type": "filter", "path": "source_verification_status" },
    { "type": "filter", "path": "language" }
  ]
}
```

- **Atlas Index #2 of 3 — Full-Text Search (`bm25_index_chunks`):**
```json
{
  "mappings": {
    "dynamic": false,
    "fields": {
      "text": { "type": "string" },
      "metadata": {
        "type": "document",
        "fields": {
          "document_title": { "type": "string" },
          "section_title": { "type": "string" }
        }
      },
      "domain": { "type": "token" },
      "state_code": { "type": "token" },
      "source_verification_status": { "type": "token" }
    }
  }
}
```
*(Index #3 of 3 is intentionally kept unused on M0 as safety headroom.)*

### 3.9 `chat_sessions`, `chat_messages` & `ai_telemetry_logs`
- `chat_sessions` and `chat_messages` belong strictly to the owning `user_id` and are deleted upon account deletion.
- `ai_telemetry_logs` stores **PII-redacted, anonymized** query metrics (`domain`, `language`, `top_vector_score`, `top_rrf_score`, `abstained`, `latency_ms`, `feedback`, `created_at`) so Admins can monitor RAG quality and knowledge gaps without accessing private citizen chat transcripts or PII.

### 3.10 `metasearch_cache` & `audit_logs`
- `metasearch_cache`: `{ query_hash (Unique), domain, official_candidates, general_results, expires_at (TTL 12h) }`.
- `audit_logs`: Immutable trail of all CMS & Admin actions (`actor_id`, `actor_role`, `action`, `target_collection`, `target_id`, `reason`, `changes_summary`, `created_at`).
