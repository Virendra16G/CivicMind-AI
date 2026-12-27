# Centralized RAG Architecture — CivicMind AI

## 1. Core Design Goals

1. **Verifiable, Grounded Answers (Not Unverifiable Promises):** Instead of promising an unrealistic "absolute zero hallucinations" guarantee, CivicMind AI enforces **strict retrieval grounding, deterministic post-generation citation validation, deterministic eligibility math, and measurable RAG quality benchmarks** verified on an automated evaluation dataset.
2. **Bilingual Cross-Lingual Retrieval (Marathi + English):** A Marathi query can retrieve verified English circulars and vice versa using CPU-friendly multilingual embeddings.
3. **Verified-Source Isolation:** Retrieval filters strictly on `source_verification_status == "verified"` (human-verified official documents), scoped by `domain` (`scholarship`, `agriculture`, `welfare`) and `state_code` (`MH`, `CENTRAL`).
4. **Deterministic Eligibility Integration:** Eligibility calculations are **never** delegated to the LLM—the RAG orchestrator invokes the deterministic `EligibilityRuleEvaluator` whenever eligibility is asked for a known scheme.

---

## 2. End-to-End Architecture

```mermaid
flowchart LR
    subgraph Ingestion["1. Verified CMS Ingestion Pipeline (CPU-Friendly)"]
        Src["Official PDF / HTML"] --> Allow["Allowlist + Redirect Validation + SHA-256 Dedup"]
        Allow --> Extract["PyMuPDF + pdfplumber + Trafilatura (+ Optional OCR)"]
        Extract --> Clean["Unicode NFC (Devanagari/EN) & Boilerplate Removal"]
        Clean --> Chunk["Structure-Aware Chunking (500-750 tokens, 15% overlap)"]
        Chunk --> EmbedDoc["CPU Multilingual Embeddings (multilingual-e5-base, 768-dim)"]
        EmbedDoc --> Store[("MongoDB document_chunks")]
    end

    subgraph Retrieval["2. Online Citizen Query Pipeline"]
        Q["Query (EN/MR) + Consented Profile (Optional)"] --> Intent{"Eligibility Check for Known Scheme?"}
        Intent -- Yes --> DetEngine["Deterministic Eligibility Engine (Pure Python)"]
        Intent -- No --> Hybrid["Hybrid Search: Atlas Vector + Atlas BM25"]
        DetEngine --> Hybrid
        Hybrid --> RRF["Reciprocal Rank Fusion (RRF)"]
        RRF --> Gate{"Calibrated Score >= tau?"}
        Gate -- No --> Abstain["Honest Abstention + Optional Metasearch Link"]
        Gate -- Yes --> Gen["Grounded LLM Prompt + Deterministic Verdict"]
        Gen --> Verify["Post-Generation Citation & URL Verifier"]
        Verify --> Out["Verified Bilingual Answer + Last-Verified Badges"]
    end

    Store --> Hybrid
```

---

## 3. Document Ingestion Pipeline (`backend/app/modules/rag/ingestion.py`)

1. **Source & URL Validation:** Every source URL must pass `SourceValidator` (HTTPS-only, SSRF IP block, max 3 redirect hops, final hostname checked against `source_registry` allowlist). New documents enter as `allowlisted_unreviewed` and only become searchable in RAG once a Content Manager sets `source_verification_status = "verified"` with `last_verified_at`.
2. **Extraction (CPU-Friendly):**
   - Digital PDFs: `PyMuPDF (fitz)` for page-numbered text + `pdfplumber` for fee/income tables converted to Markdown.
   - Scanned Marathi GRs: Detected when text density < 50 chars/page; routed to optional `pytesseract` (`mar+eng`) or flagged for manual review.
   - Official HTML: `trafilatura` strips menus/footers while preserving headings and lists.
3. **Cleaning & Chunking:** Unicode NFC normalization (critical for Marathi Devanagari matras), header/footer stripping, and `RecursiveCharacterTextSplitter` (500–750 tokens, 15% overlap) preserving Markdown tables.
4. **CPU-Compatible Embeddings:** Default to `intfloat/multilingual-e5-base` (768-dim, ONNX/CPU runtime, `"passage: "` prefix for documents and `"query: "` prefix for queries). Runs comfortably on an 8 GB RAM CPU laptop without GPU.

---

## 4. Hybrid Retrieval, Deterministic Eligibility & Grounding

### Step 1: Privacy-Safe Profile Context
- Citizen profile attributes are **only** included when `citizen_profiles.consent.ai_context_consent == true` AND the user enables profile context for the chat.
- Only anonymized eligibility attributes (e.g., `state=MH, category=OBC, income_bracket=<=2.5L, education=undergraduate`) are passed—never name, email, or exact identifiers.

### Step 2: Deterministic Eligibility Routing
- If the citizen asks an eligibility question targeting a structured scheme in `schemes`, the backend runs `EligibilityRuleEvaluator` (pure Python rules) first.
- The LLM receives the **immutable pass/fail rule breakdown** and is instructed solely to explain those results clearly in English or Marathi—never to recalculate or override the verdict.

### Step 3: Hybrid Search (Atlas Vector + Atlas BM25) & RRF
- **Lane A (`$vectorSearch`):** Top-15 semantic matches using `vector_index_chunks`, pre-filtered by `source_verification_status: "verified"`, `domain`, and `state_code`.
- **Lane B (`$search` BM25):** Top-15 lexical matches using `bm25_index_chunks` for exact acronyms, scheme names, and GR numbers (e.g., `MahaDBT`, `PM-KISAN`, `GR 2024`).
- **Fusion (RRF):** Combines both ranked lists with zero extra RAM/CPU:
  $$\text{RRF}(d) = \frac{1}{60 + \text{rank}_{\text{vector}}(d)} + \frac{1}{60 + \text{rank}_{\text{bm25}}(d)}$$
- Optional cross-encoder reranking (`ENABLE_RERANKER=false` by default) remains disabled on CPU dev machines.

### Step 4: Calibrated Confidence Gating (No Arbitrary Thresholds)
We do **not** hardcode guessed similarity thresholds. Instead, thresholds are **empirically calibrated** in Phase 3 using our Evaluation Dataset:
1. Run the hybrid retriever across the stratified **Calibration Set** (answerable English, answerable Marathi, cross-lingual EN↔MR, and out-of-scope/unanswerable queries).
2. Measure the distribution of `top_vector_score` and `top_rrf_score` for answerable vs. unanswerable queries, plotting Precision-Recall curves.
3. Select the operating threshold pair `(\tau_{\text{vec}}, \tau_{\text{rrf}})` that achieves **≥ 95% abstention accuracy on unanswerables** while keeping **false abstentions < 10%** on answerable queries.
4. Store calibrated thresholds in `backend/app/modules/rag/calibration.yaml` (overridable via `.env`) and **re-calibrate whenever the embedding model, chunk size, or corpus changes significantly**.

### Step 5: Post-Generation Citation & URL Verification
After the LLM generates a response with inline `[Source N]` tags:
- A deterministic Python verifier checks that:
  1. Every `[Source N]` index exists in the retrieved chunk list.
  2. Every URL returned in the response payload comes **exclusively** from the retrieved chunks' verified `metadata.source_url` (any hallucinated URL in text is stripped/blocked).
  3. Each citation displays its `last_verified_at` timestamp (and a staleness notice if `next_review_due_at` has passed).

---

## 5. Measurable RAG Quality Benchmarks (SLOs)

Before Phase 3 and Phase 7 sign-off, the RAG pipeline must pass automated evaluation on `backend/tests/rag_eval/golden_qa.json` (minimum 60 curated queries: 20 EN answerable, 20 MR answerable, 10 cross-lingual EN↔MR, and 15 unanswerable/trap queries):

| Metric | Measurement Method | Target Benchmark |
| :--- | :--- | :---: |
| **Retrieval Recall@5** | Expected gold document/chunk appears in top-5 RRF results | **≥ 85%** |
| **Faithfulness / Groundedness** | Claim-level verification against retrieved chunks (LLM-as-judge + human spot audit) | **≥ 95%** |
| **Unsupported / Fabricated Claim Rate** | Claims not entailed by retrieved sources (amounts, deadlines, eligibility) | **< 3%** |
| **Citation URL Integrity** | Deterministic check that 100% of returned URLs match stored verified `source_url`s | **100%** |
| **Unanswerable Abstention Accuracy** | Correctly abstains on out-of-scope / unverified trap queries | **≥ 95%** |
| **False Abstention Rate** | Incorrectly refuses to answer valid in-corpus queries | **< 10%** |
| **Eligibility Consistency** | Agreement between AI explanation and Deterministic Eligibility Engine verdict | **100%** |
| **P95 End-to-End Latency** | Total response time (CPU embedding + Atlas hybrid search + LLM) | **≤ 4.5 s** |
