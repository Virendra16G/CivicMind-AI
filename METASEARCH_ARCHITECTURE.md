# Independent Metasearch Architecture — CivicMind AI

## 1. Purpose & Independence

The **Metasearch Engine** (`backend/app/modules/metasearch/`) is a standalone module that aggregates live search results across approved providers, deduplicates and ranks them, and **strictly separates verified/allowlisted official sources from unverified general web results**.

Crucial Architecture Principle:
> **A `.gov.in` or `.maharashtra.gov.in` domain suffix alone NEVER marks a page as "Verified".**  
> Suffixes are only a preliminary signal. Live metasearch results are always labeled accurately based on our **official-domain allowlist, redirect validation, and human curator verification status**.

---

## 2. Ethical & Compliance Rules

- **No unauthorized scraping:** Never scrape search engines or portals against their Terms of Service or bypass CAPTCHAs/rate limits.
- **Approved providers only:** Self-hosted **SearXNG** (Docker profile `--profile search`) plus optional free-tier APIs (**Brave Search API** 2,000/mo free; **Tavily** 1,000/mo free).
- **Respectful caching:** Normalized queries are cached in MongoDB (`metasearch_cache`, 12-hour TTL).

---

## 3. Metasearch Pipeline Flow

```mermaid
flowchart TB
    Query["Query + Domain + Language"] --> Cache{"Check MongoDB metasearch_cache"}
    Cache -- Hit --> ReturnCached["Return Cached Results"]
    Cache -- Miss --> Expand["Dual-Lane Query Builder"]

    Expand --> Lane1["Lane 1: Official Allowlist Query (scoped to curated MH & Central hosts)"]
    Expand --> Lane2["Lane 2: General Web Query (domain + Maharashtra context)"]

    Lane1 --> FanOut["Async Provider Fan-Out (Timeout: 4s each)"]
    Lane2 --> FanOut

    subgraph Providers["Pluggable Providers"]
        P1["SearXNG (Self-Hosted Free)"]
        P2["Brave Search API (Optional Free)"]
        P3["Tavily API (Optional Free)"]
    end

    FanOut --> P1 & P2 & P3
    P1 & P2 & P3 --> Dedup["URL Canonicalization & Deduplication"]
    Dedup --> Verify["Allowlist Lookup + Safe Redirect Validator + KB Verification Check"]
    Verify --> Rank["Trust-Aware Ranking"]
    Rank --> Split["Separate Buckets: Official Sources vs General Web (Unverified)"]
    Split --> SaveCache["Save to metasearch_cache (TTL 12h)"]
    SaveCache --> Response["Return Structured JSON"]
```

---

## 4. Official-Domain Allowlist & Redirect Validation

Every candidate URL goes through `SourceValidator` (`backend/app/modules/metasearch/validator.py`):

1. **Curated Official-Domain Allowlist (`source_registry` collection + versioned seed YAML):**
   - Contains exact approved hostnames (e.g., `mahadbt.maharashtra.gov.in`, `krishi.maharashtra.gov.in`, `aaplesarkar.mahaonline.gov.in`, `gr.maharashtra.gov.in`, `pmkisan.gov.in`, `scholarships.gov.in`, `myscheme.gov.in`, `india.gov.in`).
   - Unknown subdomains or arbitrary `.gov.in` pages are **not** automatically promoted to Tier 1 Verified.
2. **Safe Redirect Validation (SSRF & Open-Redirect Defense):**
   - Enforces `https://` scheme only.
   - Resolves DNS and blocks private/loopback/link-local IP ranges (prevents SSRF).
   - Performs lightweight `HEAD` (fallback `GET` with small byte cap) following **at most 3 redirects** within a 2-second timeout.
   - Verifies that the **final `resolved_url` hostname** is still present on the official allowlist. If an allowlisted host redirects to an external third-party site, it is immediately downgraded to `unverified_web` and flagged.
3. **Human Verification Cross-Check:**
   - Cross-references `resolved_url` against CivicMind AI's `documents` and `schemes` collections to attach:
     - `source_verification_status`: `"verified"` | `"allowlisted_unreviewed"` | `"stale"` | `"unverified_web"`
     - `last_verified_at`: ISO timestamp (if human-verified in CivicMind AI, else `null`).

---

## 5. Transparent Result Labeling & Trust Tiering

| Status (`source_verification_status`) | UI Badge | Meaning |
| :--- | :--- | :--- |
| **`verified`** | **Curator-Verified Official Source** *(Green + `Last verified: YYYY-MM-DD`)* | Matches official allowlist, passed redirect check, AND explicitly reviewed by a CivicMind AI Content Manager within its freshness window. |
| **`allowlisted_unreviewed`** | **Official Portal (Live — Not Yet Reviewed)** *(Blue)* | Final resolved host is on the curated official government allowlist and passed redirect checks, but this specific page has not yet been reviewed by a Content Manager. |
| **`stale`** | **Official Source (Needs Re-verification)** *(Amber)* | Previously verified, but `next_review_due_at` has passed. |
| **`unverified_web`** | **General Web (Unverified)** *(Neutral Gray)* | General web page, news, or blog. Displayed in a separate section with an explicit disclaimer. |

### Ranking Formula
$$\text{FinalScore} = (0.45 \times \text{RelevanceScore}) + (0.35 \times \text{VerificationWeight}) + (0.10 \times \text{MultiProviderAgreement}) + (0.10 \times \text{FreshnessScore})$$
- `VerificationWeight`: `verified = 1.0`, `allowlisted_unreviewed = 0.75`, `stale = 0.45`, `unverified_web = 0.0`.
- **Strict Separation:** The API returns `official_results` (`verified`, `allowlisted_unreviewed`, `stale`) and `general_results` (`unverified_web`) as two separate arrays so the UI never blends official portals with unverified blogs.

---

## 6. Deduplication & Normalization

1. **URL Canonicalization:** Lowercase scheme/host, strip tracking parameters (`utm_*`, `fbclid`, `gclid`), normalize trailing slashes.
2. **Merge Duplicates:** When multiple providers return the same canonical URL, merge into one entry, preserve the richest snippet and publication/update date, and boost `MultiProviderAgreement`.

---

## 7. Human-in-the-Loop Integration with RAG

1. **Live Fallback (Read-Only):** When RAG abstains due to calibrated confidence gating, the UI offers a one-click **"Search Official Government Portals"** action via Metasearch, clearly labeled as live web results rather than verified knowledge-base answers.
2. **Suggest Official Source:** Citizens and Admins can click **"Suggest for Knowledge Base"** on any allowlisted result, queuing it in `cms/suggested-sources` for human verification, redirect check, and RAG ingestion. Unreviewed web results are **never** auto-ingested into `document_chunks`.
