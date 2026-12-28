"""Phase 5 Independent Metasearch & Admin Review Queue REST endpoints."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request, status

from app.api.deps import get_current_user, require_roles
from app.core.config import Settings, get_settings
from app.core.rate_limit import SlidingWindowRateLimiter
from app.database.mongodb import mongodb_manager
from app.modules.metasearch.review_service import (
    approve_and_ingest_queue_item,
    list_review_queue,
    reject_queue_item,
    submit_to_review_queue,
)
from app.modules.metasearch.service import run_metasearch
from app.schemas.metasearch import (
    MetasearchQueryRequest,
    MetasearchQueryResponse,
    QueueApproveRequest,
    QueueRejectRequest,
    QueueSubmissionRequest,
    ReviewQueueItemResponse,
    ReviewQueueStatus,
)

router = APIRouter(tags=["Independent Metasearch"])
CurrentUserDep = Annotated[dict[str, Any], Depends(get_current_user)]
AdminDep = Annotated[dict[str, Any], Depends(require_roles("admin"))]
SettingsDep = Annotated[Settings, Depends(get_settings)]

metasearch_rate_limiter = SlidingWindowRateLimiter()


def enforce_metasearch_rate_limit(
    request: Request,
    settings: SettingsDep,
) -> None:
    client_ip = request.client.host if request.client else "unknown"
    metasearch_rate_limiter.check(
        key=f"metasearch:{client_ip}",
        max_requests=settings.metasearch_rate_limit_max_requests,
        window_seconds=60,
    )


@router.post(
    "/metasearch/query",
    response_model=MetasearchQueryResponse,
    dependencies=[Depends(enforce_metasearch_rate_limit)],
)
async def query_metasearch(
    payload: MetasearchQueryRequest,
    settings: SettingsDep,
) -> MetasearchQueryResponse:
    db = mongodb_manager.get_database()
    return await run_metasearch(db, payload=payload, settings=settings)


@router.post(
    "/metasearch/queue",
    response_model=ReviewQueueItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def queue_metasearch_result(
    payload: QueueSubmissionRequest,
    current_user: CurrentUserDep,
) -> ReviewQueueItemResponse:
    db = mongodb_manager.get_database()
    return await submit_to_review_queue(db, payload=payload, actor=current_user)


@router.get("/admin/metasearch/queue", response_model=list[ReviewQueueItemResponse])
async def get_metasearch_queue(
    _admin: AdminDep,
    review_status: Annotated[ReviewQueueStatus | None, Query()] = None,
) -> list[ReviewQueueItemResponse]:
    db = mongodb_manager.get_database()
    return await list_review_queue(db, review_status=review_status)


@router.post(
    "/admin/metasearch/queue/{item_id}/approve",
    response_model=ReviewQueueItemResponse,
)
async def approve_metasearch_item(
    item_id: str,
    payload: QueueApproveRequest,
    admin_user: AdminDep,
    settings: SettingsDep,
) -> ReviewQueueItemResponse:
    db = mongodb_manager.get_database()
    return await approve_and_ingest_queue_item(
        db,
        item_id=item_id,
        payload=payload,
        admin_user=admin_user,
        settings=settings,
    )


@router.post(
    "/admin/metasearch/queue/{item_id}/reject",
    response_model=ReviewQueueItemResponse,
)
async def reject_metasearch_item(
    item_id: str,
    payload: QueueRejectRequest,
    admin_user: AdminDep,
) -> ReviewQueueItemResponse:
    db = mongodb_manager.get_database()
    return await reject_queue_item(
        db,
        item_id=item_id,
        payload=payload,
        admin_user=admin_user,
    )
