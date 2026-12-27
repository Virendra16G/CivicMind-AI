# Project Overview — CivicMind AI

## 1. Problem Statement

Indian citizens—especially students, farmers, and low-income families—struggle to access government welfare schemes and scholarships due to:
- **Fragmented portals:** Information is scattered across Central portals (`myscheme.gov.in`, `scholarships.gov.in`, `pmkisan.gov.in`) and Maharashtra portals (`mahadbt.maharashtra.gov.in`, `aaplesarkar.mahaonline.gov.in`, `krishi.maharashtra.gov.in`).
- **Complex bureaucratic language:** Government Resolutions (GRs) and eligibility PDFs are lengthy, legalistic, and difficult to interpret.
- **Language barriers:** Many official documents exist only in formal Marathi or technical English, leaving citizens unsure whether they qualify.
- **Misinformation & outdated links:** Generic web searches often surface clickbait blogs with outdated deadlines or incorrect eligibility conditions.

## 2. Vision & Mission

**CivicMind AI** bridges this gap by acting as a trustworthy, bilingual (Marathi + English), AI-powered citizen assistant.

Starting with **Maharashtra, India** and architected from day one for **pan-India expansion**, CivicMind AI:
- Matches citizens to schemes they actually qualify for.
- Explains eligibility, benefits, required documents, and application steps in simple language.
- Grounds every AI answer in verified official documents with clickable citations.
- Separates official government web sources from general web results via an independent metasearch engine.

---

## 3. Target User Personas & Roles

### Citizen Personas (Role: `citizen`)
1. **The Student (Scholarship Seeker):** An undergraduate student from Pune or Nagpur looking for MahaDBT Post-Matric scholarships or private merit grants, needing clear income limits, caste/domicile document checklists, and deadline reminders.
2. **The Farmer (Agriculture Seeker):** A small-scale farmer in Marathwada or Vidarbha checking eligibility for PM-KISAN, Namo Shetkari Mahasanman Nidhi, drip irrigation subsidies, or crop insurance in **Marathi**.
3. **The Household Applicant (Welfare Seeker):** A citizen exploring women & child welfare (e.g., Majhi Ladki Bahin Yojana), healthcare support (MJPJAY / Ayushman Bharat), or housing schemes (PMAY / Gharkul) for their family.

### Operational Roles
- **Content Manager (`content_manager`):** Uploads official PDFs/GRs, creates or updates structured scheme entries, verifies official links, and manages knowledge base freshness across all three domains.
- **Administrator (`admin`):** Manages user accounts and roles, audits content quality, monitors AI query logs and grounding quality, and views platform analytics.

---

## 4. Three Integrated Domains

| Domain | Scope (Phase 1 — Maharashtra + Central) | Core Features |
| :--- | :--- | :--- |
| **A. Scholarship Intelligence** | MahaDBT scholarships, National Scholarship Portal (NSP), verified private/CSR scholarships | Education/category/income/district search, personalized recommendations, deadline tracker, document checklist, RAG Q&A |
| **B. Agriculture Intelligence** | MahaDBT Farmer schemes, Krishi Vibhag subsidies, PM-KISAN, PMFBY, Namo Shetkari | Crop/landholding eligibility checks, subsidy calculator/summary, Marathi & English RAG assistant, official portal guidance |
| **C. Citizen Welfare Intelligence** | Maharashtra state welfare + Central welfare (Women & Child, Youth, Health, Housing, Social Security) | Family/profile-based discovery, plain-language eligibility explanation, required documents, saved scheme tracking |

---

## 5. Multi-State Expansion Readiness

Although Phase 1 focuses on **Maharashtra (`state_code: "MH"`)** and **Central India (`state_code: "CENTRAL"`)**, the platform avoids hardcoding Maharashtra-specific logic:
- Every scheme, document, and vector chunk stores `state_code` and `language`.
- UI strings use `i18next` JSON namespaces (`en`, `mr`), making adding Hindi (`hi`), Gujarati (`gu`), or Tamil (`ta`) a translation-file addition rather than a code rewrite.
- Eligibility rules are stored as structured JSON criteria rather than hardcoded `if/else` statements.

---

## 6. Technical Risks & Mitigations

| Risk | Severity | Impact | Mitigation Strategy |
| :--- | :---: | :--- | :--- |
| **AI Hallucination** (fake eligibility, wrong deadlines, broken URLs) | Critical | Citizens misinformed; destroys trust | Strict RAG grounding prompt, similarity score threshold, mandatory source citations, deterministic rule engine for eligibility, and explicit "Information not verified" fallback. |
| **Scanned Marathi PDFs** (image-only Government Resolutions) | High | Standard PDF parsers extract gibberish or empty text | Use `PyMuPDF` + `pdfplumber` for digital PDFs, detect low text density, and route scanned PDFs to an OCR fallback (`Tesseract` with `mar+eng` packs) or Content Manager review queue. |
| **MongoDB Atlas M0 Free Tier Limits** (512 MB storage) | Medium | Exceeding storage if raw PDFs are stored inside MongoDB | Never store raw PDF binaries in MongoDB; store only cleaned text chunks and compressed metadata. Store raw PDFs on Cloudflare R2 (10 GB free) or local disk in dev. |
| **LLM Rate Limits on Free Tiers** | Medium | Chat assistant slows down or errors during demos | Implement a provider-agnostic `LLMProvider` wrapper supporting Gemini Free Tier, Groq Free Tier, and local Ollama fallback, plus response caching for frequent queries. |
| **Outdated Scheme Information** | High | Deadlines pass or GRs are amended | Store `effective_date`, `deadline`, `last_verified_at`, and `verification_status` on every scheme; highlight stale schemes in the Content Manager dashboard; use Metasearch to surface recent updates. |
| **Team Learning Curve** (FastAPI, MongoDB Vector Search, React Native) | Medium | Slower initial velocity | Keep architecture modular and clean (no over-engineered microservices), share TypeScript types between Web & Mobile, use Docker Compose for one-command local setup, and build phase by phase. |
| **Metasearch ToS / Rate Blocking** | Medium | Search provider blocks requests | Never scrape Google/Bing directly; use self-hosted **SearXNG** and official free-tier search APIs (Brave/Tavily) with aggressive MongoDB TTL caching. |

---

## 7. Free Services, APIs & Cost Analysis

CivicMind AI is designed to run at **₹0 / $0 per month** during development, testing, and initial MVP launch.

| Component | Recommended Free Option | Free Limits | Paid Upgrade Path (Only When Scaling) |
| :--- | :--- | :--- | :--- |
| **Database + Vector Search** | MongoDB Atlas M0 | 512 MB storage, shared RAM, Atlas Vector Search included | Atlas M10 (~$57/mo) or move vectors to Qdrant Cloud |
| **LLM (Generation)** | Google Gemini API Free Tier / Groq Free Tier / Local Ollama | Generous free RPM/RPD for dev & demos; Ollama is unlimited locally | Gemini Flash Pay-as-you-go (very low cost per 1M tokens) |
| **Embeddings** | Local Hugging Face (`intfloat/multilingual-e5-base` or `BAAI/bge-m3`) | 100% Free & open-source (runs on CPU/GPU) | Self-hosted inference or Hugging Face Inference Endpoints |
| **Metasearch** | Self-hosted SearXNG (Docker) + Brave Search API Free Tier | SearXNG: Unlimited self-hosted; Brave: 2,000 queries/mo free | Brave / Tavily paid plans (~$5–$30/mo) |
| **PDF / File Storage** | Local disk (dev) / Cloudflare R2 (prod) | 10 GB storage, zero egress fees | $0.015 / GB / month beyond 10 GB |
| **Web Hosting** | Vercel or Cloudflare Pages | Free hobby/open-source tier with HTTPS & CI/CD | Pro plan (~$20/mo) |
| **Backend Hosting** | Render / Railway / Fly.io / Hugging Face Spaces | Free tier (Render spins down after inactivity; HF Spaces 16GB RAM CPU free) | Render Starter ($7/mo) or Railway (~$5–$10/mo) for always-on |
| **Android Builds** | Expo EAS Build | 30 free Android builds/month | EAS Production plan if needed |
| **CI/CD & Source Control** | GitHub + GitHub Actions | 2,000 free CI minutes/month for private repos; unlimited for public | GitHub Team |

> **Cost Rule:** No paid API key will be introduced without explicit team approval and a working free/open-source alternative configured in `.env.example`.
