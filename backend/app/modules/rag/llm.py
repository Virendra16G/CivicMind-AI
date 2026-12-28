"""Provider-agnostic LLM adapters + deterministic post-generation citation verifier."""

import logging
import re

import httpx

from app.core.config import Settings
from app.modules.rag.retriever import RetrievedChunk

logger = logging.getLogger("civicmind.rag.llm")

_URL_RE = re.compile(r"https?://[^\s\)\]]+", re.IGNORECASE)
_CITATION_TAG_RE = re.compile(r"\[Source\s+(\d+)\]")


def _build_grounded_system_prompt(language: str) -> str:
    lang_label = "Marathi (मराठी)" if language == "mr" else "English"
    return (
        "You are CivicMind AI, a trustworthy Indian government scheme assistant.\n"
        f"Respond clearly and simply in {lang_label}.\n"
        "STRICT GROUNDING RULES:\n"
        "1. Use ONLY the provided numbered [Source N] evidence blocks and any deterministic "
        "eligibility verdict.\n"
        "2. NEVER invent rupee amounts, income limits, deadlines, rules, or URLs.\n"
        "3. Cite supporting evidence inline using [Source 1], [Source 2], etc.\n"
        "4. If a detail is missing from the sources, explicitly state that it is not "
        "available in the verified documents.\n"
        "5. Clearly distinguish verified document facts from general guidance."
    )


def verify_and_sanitize_citations(answer: str, chunks: list[RetrievedChunk]) -> str:
    """Deterministic post-check: strip any URL not present in verified retrieved chunks."""
    allowed_urls = {c.source_url.rstrip("/") for c in chunks if c.source_url}

    def _replace_url(match: re.Match[str]) -> str:
        found = match.group(0).rstrip(".,;:")
        if found.rstrip("/") in allowed_urls:
            return match.group(0)
        return "[unverified link removed]"

    sanitized = _URL_RE.sub(_replace_url, answer)

    # Remove out-of-range [Source N] indices
    max_idx = len(chunks)

    def _check_tag(match: re.Match[str]) -> str:
        idx = int(match.group(1))
        return match.group(0) if 1 <= idx <= max_idx else ""

    return _CITATION_TAG_RE.sub(_check_tag, sanitized).strip()


def _extractive_grounded_answer(
    *,
    query: str,
    chunks: list[RetrievedChunk],
    language: str,
    eligibility_note: str | None,
) -> str:
    """100% free, zero-hallucination extractive grounded answer synthesizer."""
    lines: list[str] = []
    if eligibility_note:
        if language == "mr":
            lines.append(f"प्राथमिक नियम-आधारित पात्रता तपासणी (अधिकृत मंजुरी नाही): {eligibility_note}")
        else:
            lines.append(
                f"Preliminary Rule-Based Eligibility Check (not official approval): "
                f"{eligibility_note}"
            )

    if language == "mr":
        lines.append("प्रमाणित अधिकृत दस्तऐवजांनुसार माहिती:")
    else:
        lines.append("Based on verified official documents in CivicMind AI:")

    for idx, ch in enumerate(chunks[:3], start=1):
        snippet = " ".join(ch.text.split())
        if len(snippet) > 320:
            snippet = snippet[:317].rstrip() + "..."
        lines.append(f"- {snippet} [Source {idx}]")

    if language == "mr":
        lines.append(
            "टीप: अद्ययावत तारखा व अंतिम अटींसाठी कृपया खालील अधिकृत पोर्टल लिंक तपासा."
        )
    else:
        lines.append(
            "Note: For live application dates or updates not covered above, please confirm "
            "directly on the cited official government portal."
        )
    return "\n".join(lines)


async def generate_grounded_answer(
    *,
    query: str,
    chunks: list[RetrievedChunk],
    language: str,
    eligibility_note: str | None,
    settings: Settings,
) -> str:
    """Generate a grounded bilingual response using configured provider with safe fallback."""
    context_blocks = "\n\n".join(
        f"[Source {i}] Title: {c.document_title} (Page {c.page_number}, v{c.document_version})\n"
        f"Content: {c.text}"
        for i, c in enumerate(chunks, start=1)
    )
    user_prompt = f"Citizen Question: {query}\n\n"
    if eligibility_note:
        user_prompt += f"Deterministic Eligibility Verdict (immutable): {eligibility_note}\n\n"
    user_prompt += f"Verified Evidence:\n{context_blocks}"

    raw_answer: str | None = None
    provider = settings.llm_provider

    try:
        if provider == "gemini" and settings.gemini_api_key:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
            )
            sys_prompt = _build_grounded_system_prompt(language)
            payload = {
                "system_instruction": {"parts": [{"text": sys_prompt}]},
                "contents": [{"parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": 0.1},
            }
            async with httpx.AsyncClient(timeout=20.0) as client:
                r = await client.post(url, json=payload)
                r.raise_for_status()
                raw_answer = r.json()["candidates"][0]["content"]["parts"][0]["text"]

        elif provider == "groq" and settings.groq_api_key:
            async with httpx.AsyncClient(timeout=20.0) as client:
                r = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                    json={
                        "model": settings.groq_model,
                        "temperature": 0.1,
                        "messages": [
                            {"role": "system", "content": _build_grounded_system_prompt(language)},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                r.raise_for_status()
                raw_answer = r.json()["choices"][0]["message"]["content"]

        elif provider == "ollama":
            async with httpx.AsyncClient(timeout=30.0) as client:
                r = await client.post(
                    f"{settings.ollama_base_url.rstrip('/')}/api/chat",
                    json={
                        "model": settings.ollama_model,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": _build_grounded_system_prompt(language)},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                r.raise_for_status()
                raw_answer = r.json()["message"]["content"]
    except Exception as exc:
        logger.warning(
            "LLM provider '%s' failed (%s); falling back to grounded extractive.",
            provider,
            exc,
        )

    if not raw_answer:
        raw_answer = _extractive_grounded_answer(
            query=query,
            chunks=chunks,
            language=language,
            eligibility_note=eligibility_note,
        )

    return verify_and_sanitize_citations(raw_answer, chunks)
