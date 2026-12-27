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

## Planned Repository Structure

```text
civicmind-ai/
├── docs/                           # Additional diagrams, ADRs, and guides
├── apps/
│   ├── web/                        # React + TypeScript + Vite + Tailwind CSS
│   └── mobile/                     # React Native (Expo) + TypeScript (Android)
├── packages/
│   └── shared/                     # Shared TypeScript types, Zod schemas, i18n keys
├── backend/
│   ├── app/
│   │   ├── core/                   # Config, security, JWT, logging, exceptions
│   │   ├── db/                     # MongoDB connection, indexes, repositories
│   │   ├── modules/
│   │   │   ├── auth/               # Registration, login, refresh, RBAC
│   │   │   ├── profiles/           # Citizen profiles & preferences
│   │   │   ├── schemes/            # Scheme catalog, eligibility engine, saved schemes
│   │   │   ├── rag/                # Ingestion, chunking, embeddings, hybrid retrieval, LLM
│   │   │   ├── metasearch/         # Multi-provider search, dedup, govt ranking
│   │   │   ├── cms/                # Content manager document & scheme workflows
│   │   │   └── admin/              # User management, analytics, audit logs
│   │   └── main.py                 # FastAPI entrypoint
│   ├── tests/                      # Unit, integration, and RAG evaluation tests
│   ├── Dockerfile
│   └── .env.example
├── infra/
│   ├── docker-compose.yml          # Local MongoDB Atlas, SearXNG, Backend, Web
│   └── searxng/                    # SearXNG settings for ethical metasearch
├── .github/workflows/              # CI linting, type-checking, automated tests
└── *.md                            # Master architecture & planning documentation
```

---

## Architecture & Planning Documentation

This repository is currently in the **Architecture & Initialization Phase**. Read the planning documents in order:

1. [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — Vision, user personas, domains, risks, and free-tier cost analysis.
2. [TECH_STACK.md](TECH_STACK.md) — Final technology choices explained simply, with free/open-source alternatives.
3. [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) — High-level architecture, module boundaries, security, and scalability.
4. [DATABASE_DESIGN.md](DATABASE_DESIGN.md) — MongoDB collections, schemas, relationships, and vector/text indexes.
5. [RAG_ARCHITECTURE.md](RAG_ARCHITECTURE.md) — Document ingestion, bilingual embeddings, hybrid retrieval, and anti-hallucination guardrails.
6. [METASEARCH_ARCHITECTURE.md](METASEARCH_ARCHITECTURE.md) — Multi-provider search, deduplication, government domain ranking, and RAG integration.
7. [API_DESIGN.md](API_DESIGN.md) — REST API contracts, authentication, RBAC matrix, and OpenAPI type generation.
8. [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) — Phase-by-phase build plan, testing, deployment, and multi-agent workflow.
9. [TEAM_RESPONSIBILITIES.md](TEAM_RESPONSIBILITIES.md) — Two-developer split, GitHub workflow, PR standards, and collaboration rules.

---

## Core Engineering Principles

- **Zero Hallucination Policy:** Never fabricate scheme benefits, eligibility rules, deadlines, or official URLs. If verified data is missing, the AI explicitly says so.
- **Free & Open-Source First:** Built on free tiers and open-source tools (FastAPI, React, Expo, MongoDB Atlas M0, SearXNG, multilingual open embeddings, free-tier LLMs + local Ollama option).
- **Privacy by Design:** Collect only eligibility attributes (e.g., income bracket, district, category). Never ask for or store sensitive IDs like Aadhaar numbers or bank credentials.
- **Incremental Delivery:** Built phase by phase, keeping the application runnable and tested after every phase.
