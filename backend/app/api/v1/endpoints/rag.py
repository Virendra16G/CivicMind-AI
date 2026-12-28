"""Phase 4 RAG AI Assistant REST API endpoints (/api/v1/ai/*)."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.core.config import Settings, get_settings
from app.database.mongodb import mongodb_manager
from app.modules.rag.pipeline import (
    SUGGESTED_QUESTIONS,
    delete_chat_session,
    get_chat_session_detail,
    list_chat_sessions,
    record_message_feedback,
    run_rag_chat,
)
from app.schemas.auth import MessageResponse
from app.schemas.rag import (
    ChatRequest,
    ChatResponse,
    ChatSessionDetail,
    ChatSessionSummary,
    FeedbackRequest,
    SuggestedQuestion,
)

router = APIRouter(prefix="/ai", tags=["AI Assistant (RAG)"])
CurrentUserDep = Annotated[dict[str, Any], Depends(get_current_user)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.get("/suggested-questions", response_model=list[SuggestedQuestion])
async def get_suggested_questions() -> list[SuggestedQuestion]:
    return SUGGESTED_QUESTIONS


@router.post("/chat", response_model=ChatResponse)
async def ai_chat(
    payload: ChatRequest,
    current_user: CurrentUserDep,
    settings: SettingsDep,
) -> ChatResponse:
    db = mongodb_manager.get_database()
    return await run_rag_chat(db, payload=payload, user_doc=current_user, settings=settings)


@router.get("/sessions", response_model=list[ChatSessionSummary])
async def get_sessions(current_user: CurrentUserDep) -> list[ChatSessionSummary]:
    db = mongodb_manager.get_database()
    return await list_chat_sessions(db, current_user)


@router.get("/sessions/{session_id}", response_model=ChatSessionDetail)
async def get_session(
    session_id: str, current_user: CurrentUserDep
) -> ChatSessionDetail:
    db = mongodb_manager.get_database()
    return await get_chat_session_detail(db, current_user, session_id)


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
async def remove_session(
    session_id: str, current_user: CurrentUserDep
) -> MessageResponse:
    db = mongodb_manager.get_database()
    await delete_chat_session(db, current_user, session_id)
    return MessageResponse(message="Chat session deleted.")


@router.post("/messages/{message_id}/feedback", response_model=MessageResponse)
async def submit_feedback(
    message_id: str,
    payload: FeedbackRequest,
    current_user: CurrentUserDep,
) -> MessageResponse:
    db = mongodb_manager.get_database()
    await record_message_feedback(db, current_user, message_id, payload)
    return MessageResponse(message="Feedback recorded. Thank you!")
