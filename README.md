# CivicMind AI

**An AI-Powered Citizen Assistance Platform for Government Schemes, Scholarships, Agriculture, and Public Welfare**

> **Initial Focus:** Maharashtra, India (English & Marathi)  
> **Future Scope:** Multi-state expansion across all Indian states and Union Territories

---

## What is CivicMind AI?

CivicMind AI is an intelligent digital assistant that helps Indian citizens discover relevant government schemes, understand eligibility rules in plain language, prepare required documents, and get verified answers grounded in official government documents.

Unlike static scheme-listing portals, CivicMind AI combines:
1. **Deterministic Eligibility Matching** — matches a citizen's profile (income, education, category, district, landholding) against structured scheme rules.
2. **Verified Bilingual RAG Assistant** — answers questions in **English** and **Marathi** directly from official PDFs, Government Resolutions (GRs), and portal pages, with source citations and zero fabrication.
3. **Government-First Metasearch Engine** — searches multiple web providers, separates verified official government domains (`*.gov.in`, `*.maharashtra.gov.in`) from general web results, and surfaces fresh updates.
4. **Unified Web & Android Experience** — responsive web app and native Android app powered by a single FastAPI backend and MongoDB database.

---

## Core Domains

| Domain | Key Capabilities |
| :--- | :--- |
| **Scholarship Intelligence** | Government & private scholarships, filtering by education/category/income/location, personalized recommendations, plain-language eligibility, document checklists, deadline tracking, and RAG Q&A. |
| **Agriculture Intelligence** | Maharashtra & Central farmer schemes, subsidies, crop support, agricultural department services, farmer eligibility checks, Marathi & English support, and RAG-based agricultural guidance. |
| **Citizen Welfare Intelligence** | Women & child welfare, student/youth programs, health assistance, housing, social security, personalized discovery, and step-by-step application guidance. |

---

## Repository Structure (Phase 0 Foundation)

```text
CivicMind-AI/
├── .github/workflows/ci.yml        # GitHub Actions CI (Ruff, Pytest, Web & Mobile checks)
├── apps/
│   ├── web/                        # React + TypeScript + Vite + Tailwind CSS
│   └── mobile/                     # React Native (Expo) + TypeScript (Android)
├── backend/
│   ├── app/
│   │   ├── api/v1/                 # Versioned REST endpoints (/api/v1/health, /health/db)
│   │   ├── core/                   # Config, logging, centralized exception handlers
│   │   ├── database/               # PyMongo Async client, index init, allowlist seed
│   │   ├── models/                 # Domain models (Phase 1+)
│   │   ├── schemas/                # Pydantic v2 request/response schemas
│   │   ├── services/               # Service layer
│   │   └── main.py                 # FastAPI entrypoint
│   ├── tests/                      # Automated pytest suites
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── shared/
│   └── api-contracts/              # Shared TypeScript API contracts
├── infrastructure/
│   └── searxng/                    # SearXNG config (Phase 4)
├── docs/                           # Windows 11 setup, Atlas M0 guide, env reference
├── docker-compose.yml              # Optional local Docker Compose stack
├── .env.example
├── .gitignore
└── *.md                            # Master architecture & planning documentation
```

---

## Setup & Architecture Documentation

- **Local Development (Windows 11 PowerShell):** [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md)
- **MongoDB Atlas M0 Free-Tier Setup:** [docs/MONGODB_ATLAS_SETUP.md](docs/MONGODB_ATLAS_SETUP.md)
- **Environment Variables Reference:** [docs/ENVIRONMENT_VARIABLES.md](docs/ENVIRONMENT_VARIABLES.md)

Architecture specifications:

1. [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — Vision, user personas, domains, risks, and free-tier cost analysis.
2. [TECH_STACK.md](TECH_STACK.md) — Final technology choices explained simply, with free/open-source alternatives.
3. [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) — High-level architecture, module boundaries, security, and scalability.
4. [DATABASE_DESIGN.md](DATABASE_DESIGN.md) — MongoDB collections, schemas, relationships, and vector/text indexes.
5. [RAG_ARCHITECTURE.md](RAG_ARCHITECTURE.md) — Document ingestion, bilingual embeddings, hybrid retrieval, and measurable RAG benchmarks.
6. [METASEARCH_ARCHITECTURE.md](METASEARCH_ARCHITECTURE.md) — Multi-provider search, allowlist + redirect validation, and RAG integration.
7. [API_DESIGN.md](API_DESIGN.md) — REST API contracts, authentication, RBAC matrix, and OpenAPI type generation.
8. [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) — Phase-by-phase build plan, testing, deployment, and multi-agent workflow.
9. [TEAM_RESPONSIBILITIES.md](TEAM_RESPONSIBILITIES.md) — Two-developer split, GitHub workflow, PR standards, and collaboration rules.

---

## Core Engineering Principles

- **Measurable Groundedness & Deterministic Eligibility:** Eligibility rules run exclusively in pure Python; AI answers follow calibrated confidence thresholds, citation URL validation, and measurable RAG benchmarks.
- **Curator-Verified Sources:** A `.gov.in` suffix alone never marks content verified—official allowlists, redirect validation, and human verification timestamps govern trust.
- **Free & Open-Source First:** Built on free tiers and open-source tools compatible with CPU-only local development.
- **Privacy & Consent by Design:** Collect only minimal eligibility attributes (never Aadhaar or bank details) with explicit DPDP-aligned consent and account deletion rights.
- **Incremental Delivery:** Built phase by phase, keeping the application runnable and tested after every phase.
