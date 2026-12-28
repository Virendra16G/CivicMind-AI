"""End-to-end Phase 4 Bilingual RAG Orchestration Pipeline."""

import time
from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import Settings
from app.database.indexes import (
    AI_TELEMETRY_COLLECTION,
    CHAT_MESSAGES_COLLECTION,
    CHAT_SESSIONS_COLLECTION,
    CITIZEN_PROFILES_COLLECTION,
    SCHEMES_COLLECTION,
)
from app.modules.rag.ingestion import detect_language
from app.modules.rag.llm import generate_grounded_answer
from app.modules.rag.retriever import hybrid_retrieve, passes_confidence_gate
from app.schemas.rag import (
    ChatMessageItem,
    ChatRequest,
    ChatResponse,
    ChatSessionDetail,
    ChatSessionSummary,
    CitationItem,
    FeedbackRequest,
    SuggestedQuestion,
)
from app.services.eligibility_engine import evaluate_scheme_eligibility

ABSTENTION_EN = (
    "I could not find sufficient verified official information in CivicMind AI's knowledge base "
    "to answer this question reliably. I do not invent government rules, amounts, or deadlines. "
    "Please verify directly on an official Maharashtra or Government of India portal."
)
ABSTENTION_MR = (
    "सिविकमाइंड एआयच्या प्रमाणित अधिकृत डेटाबेसमध्ये या प्रश्नासाठी पुरेशी माहिती आढळली नाही. "
    "मी कोणतेही सरकारी नियम, रक्कम किंवा अंतिम तारखा अंदाजाने तयार करत नाही. "
    "कृपया अधिकृत महाराष्ट्र किंवा भारत सरकारच्या पोर्टलवर माहिती तपासा."
)

SUGGESTED_QUESTIONS: list[SuggestedQuestion] = [
    SuggestedQuestion(
        domain="scholarship",
        en="What documents are required for Maharashtra OBC Post-Matric Scholarship?",
        mr="महाराष्ट्र ओबीसी मॅट्रिकोत्तर शिष्यवृत्तीसाठी कोणती कागदपत्रे आवश्यक आहेत?",
    ),
    SuggestedQuestion(
        domain="scholarship",
        en="Which scholarships can I apply for and what is the income limit?",
        mr="मी कोणत्या शिष्यवृत्तीसाठी अर्ज करू शकतो आणि उत्पन्नाची मर्यादा किती आहे?",
    ),
    SuggestedQuestion(
        domain="agriculture",
        en="How can a farmer apply for Maharashtra drip irrigation subsidy?",
        mr="शेतकरी महाराष्ट्र ठिबक सिंचन अनुदानासाठी अर्ज कसा करू शकतात?",
    ),
    SuggestedQuestion(
        domain="agriculture",
        en="What documents are needed for PM-KISAN and crop insurance?",
        mr="पीएम-किसान आणि पीक विम्यासाठी कोणती कागदपत्रे लागतात?",
    ),
    SuggestedQuestion(
        domain="welfare",
        en="What is the application procedure for Maharashtra citizen welfare schemes?",
        mr="महाराष्ट्र नागरिक कल्याण योजनांची अर्ज प्रक्रिया काय आहे?",
    ),
]


async def run_rag_chat(
    db: AsyncDatabase,
    *,
    payload: ChatRequest,
    user_doc: dict[str, Any],
    settings: Settings,
) -> ChatResponse:
    """Execute grounded bilingual RAG chat with deterministic eligibility routing & telemetry."""
    start = time.perf_counter()
    now = datetime.now(UTC)

    detected = detect_language(payload.query)
    response_lang = (
        payload.language
        if payload.language is not None
        else ("mr" if detected == "mr" else user_doc.get("preferred_language", "en"))
    )

    # Resolve or create chat session (strictly owned by user_doc["_id"])
    session_oid: ObjectId
    if payload.session_id and ObjectId.is_valid(payload.session_id):
        existing_session = await db[CHAT_SESSIONS_COLLECTION].find_one(
            {"_id": ObjectId(payload.session_id), "user_id": user_doc["_id"]}
        )
        if existing_session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found.",
            )
        session_oid = existing_session["_id"]
    else:
        title = payload.query.strip()[:80]
        res = await db[CHAT_SESSIONS_COLLECTION].insert_one(
            {
                "user_id": user_doc["_id"],
                "domain": payload.domain,
                "title": title,
                "language": response_lang,
                "created_at": now,
                "updated_at": now,
            }
        )
        session_oid = res.inserted_id

    # Save user message
    await db[CHAT_MESSAGES_COLLECTION].insert_one(
        {
            "session_id": session_oid,
            "user_id": user_doc["_id"],
            "role": "user",
            "content": payload.query.strip(),
            "language": response_lang,
            "abstained": False,
            "citations": [],
            "feedback": None,
            "created_at": now,
        }
    )

    # Optional deterministic eligibility check when scheme_id is provided + consented profile
    eligibility_note: str | None = None
    eligibility_disclaimer: str | None = None
    matched_scheme_title: str | None = None
    state_code = "MH"

    profile = await db[CITIZEN_PROFILES_COLLECTION].find_one({"user_id": user_doc["_id"]})
    if profile and profile.get("state_code"):
        state_code = profile["state_code"]

    if payload.scheme_id and ObjectId.is_valid(payload.scheme_id):
        scheme_doc = await db[SCHEMES_COLLECTION].find_one({"_id": ObjectId(payload.scheme_id)})
        if scheme_doc is not None:
            matched_scheme_title = scheme_doc["title"][response_lang]
            can_use_profile = bool(
                payload.use_profile_context
                and profile
                and (profile.get("consent") or {}).get("ai_context_consent", False)
            )
            attrs = profile if can_use_profile and profile else {"state_code": state_code}
            verdict = evaluate_scheme_eligibility(scheme_doc, attrs)
            eligibility_disclaimer = verdict.disclaimer
            summary_bits = "; ".join(c.message for c in verdict.checks[:4])
            verdict_label = (
                "preliminary rules matched" if verdict.preliminary_eligible else "review required"
            )
            eligibility_note = (
                f"Match score {verdict.match_score}% ({verdict_label}): {summary_bits}"
            )

    # Hybrid retrieval over verified document chunks
    chunks = await hybrid_retrieve(
        db,
        query=payload.query,
        settings=settings,
        domain=payload.domain,
        state_code=state_code,
    )
    top_vec_score = chunks[0].vector_score if chunks else 0.0
    confident = passes_confidence_gate(chunks)

    if not confident:
        abstained = True
        guidance_type = "abstained"
        answer = ABSTENTION_MR if response_lang == "mr" else ABSTENTION_EN
        citations: list[CitationItem] = []
    else:
        abstained = False
        guidance_type = (
            "preliminary_eligibility_plus_evidence" if eligibility_note else "verified_evidence"
        )
        answer = await generate_grounded_answer(
            query=payload.query,
            chunks=chunks,
            language=response_lang,
            eligibility_note=eligibility_note,
            settings=settings,
        )
        citations = [
            CitationItem(
                index=idx,
                document_id=c.document_id,
                document_title=c.document_title,
                source_url=c.source_url,
                source_organization=c.source_organization,
                page_number=c.page_number,
                document_version=c.document_version,
                last_verified_at=c.last_verified_at,
                snippet=c.text[:220],
                is_verified_source=True,
            )
            for idx, c in enumerate(chunks, start=1)
        ]

    latency_ms = int((time.perf_counter() - start) * 1000)

    msg_res = await db[CHAT_MESSAGES_COLLECTION].insert_one(
        {
            "session_id": session_oid,
            "user_id": user_doc["_id"],
            "role": "assistant",
            "content": answer,
            "language": response_lang,
            "abstained": abstained,
            "guidance_type": guidance_type,
            "citations": [c.model_dump(mode="json") for c in citations],
            "top_vector_score": top_vec_score,
            "latency_ms": latency_ms,
            "feedback": None,
            "created_at": datetime.now(UTC),
        }
    )
    await db[CHAT_SESSIONS_COLLECTION].update_one(
        {"_id": session_oid},
        {"$set": {"updated_at": datetime.now(UTC)}},
    )

    # PII-redacted telemetry for Admin monitoring (no user_id, email, or personal profile!)
    await db[AI_TELEMETRY_COLLECTION].insert_one(
        {
            "domain": payload.domain,
            "language": response_lang,
            "abstained": abstained,
            "top_vector_score": top_vec_score,
            "citation_count": len(citations),
            "latency_ms": latency_ms,
            "feedback": None,
            "created_at": datetime.now(UTC),
        }
    )

    return ChatResponse(
        session_id=str(session_oid),
        message_id=str(msg_res.inserted_id),
        answer=answer,
        language=response_lang,  # type: ignore[arg-type]
        abstained=abstained,
        guidance_type=guidance_type,  # type: ignore[arg-type]
        matched_scheme_title=matched_scheme_title,
        eligibility_disclaimer=eligibility_disclaimer,
        citations=citations,
        top_vector_score=top_vec_score,
        latency_ms=latency_ms,
    )


async def list_chat_sessions(
    db: AsyncDatabase, user_doc: dict[str, Any]
) -> list[ChatSessionSummary]:
    docs = (
        await db[CHAT_SESSIONS_COLLECTION]
        .find({"user_id": user_doc["_id"]})
        .sort("updated_at", DESCENDING)
        .limit(30)
        .to_list(length=30)
    )
    return [
        ChatSessionSummary(
            id=str(d["_id"]),
            title=d["title"],
            domain=d.get("domain"),
            language=d.get("language", "en"),
            created_at=d["created_at"],
            updated_at=d["updated_at"],
        )
        for d in docs
    ]


async def get_chat_session_detail(
    db: AsyncDatabase, user_doc: dict[str, Any], session_id: str
) -> ChatSessionDetail:
    if not ObjectId.is_valid(session_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    sdoc = await db[CHAT_SESSIONS_COLLECTION].find_one(
        {"_id": ObjectId(session_id), "user_id": user_doc["_id"]}
    )
    if sdoc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

    mdocs = (
        await db[CHAT_MESSAGES_COLLECTION]
        .find({"session_id": sdoc["_id"], "user_id": user_doc["_id"]})
        .sort("created_at", ASCENDING)
        .to_list(length=100)
    )
    return ChatSessionDetail(
        session=ChatSessionSummary(
            id=str(sdoc["_id"]),
            title=sdoc["title"],
            domain=sdoc.get("domain"),
            language=sdoc.get("language", "en"),
            created_at=sdoc["created_at"],
            updated_at=sdoc["updated_at"],
        ),
        messages=[
            ChatMessageItem(
                id=str(m["_id"]),
                role=m["role"],
                content=m["content"],
                language=m.get("language", "en"),
                abstained=bool(m.get("abstained", False)),
                guidance_type=m.get("guidance_type"),
                citations=[CitationItem(**c) for c in m.get("citations", [])],
                feedback=m.get("feedback"),
                created_at=m["created_at"],
            )
            for m in mdocs
        ],
    )


async def delete_chat_session(
    db: AsyncDatabase, user_doc: dict[str, Any], session_id: str
) -> None:
    if not ObjectId.is_valid(session_id):
        return
    oid = ObjectId(session_id)
    await db[CHAT_MESSAGES_COLLECTION].delete_many({"session_id": oid, "user_id": user_doc["_id"]})
    await db[CHAT_SESSIONS_COLLECTION].delete_one({"_id": oid, "user_id": user_doc["_id"]})


async def record_message_feedback(
    db: AsyncDatabase,
    user_doc: dict[str, Any],
    message_id: str,
    payload: FeedbackRequest,
) -> None:
    if not ObjectId.is_valid(message_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.")
    res = await db[CHAT_MESSAGES_COLLECTION].update_one(
        {"_id": ObjectId(message_id), "user_id": user_doc["_id"], "role": "assistant"},
        {"$set": {"feedback": payload.rating, "feedback_comment": payload.comment}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.")
