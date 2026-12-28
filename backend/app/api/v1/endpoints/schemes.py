"""Schemes catalog, deterministic eligibility, recommendations, saved & recently viewed APIs."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_current_user, get_optional_current_user, require_roles
from app.database.mongodb import mongodb_manager
from app.schemas.auth import MessageResponse
from app.schemas.scheme import (
    EligibilityCheckInput,
    EligibilityCheckResponse,
    RecentlyViewedListResponse,
    RecommendationListResponse,
    SavedSchemeCreateRequest,
    SavedSchemeItem,
    SavedSchemeListResponse,
    SavedSchemeUpdateRequest,
    SchemeCreateRequest,
    SchemeDomain,
    SchemeListResponse,
    SchemeResponse,
    SchemeStatus,
    SchemeStatusTransitionRequest,
    SchemeUpdateRequest,
    SchemeWorkflowActionRequest,
)
from app.services.scheme_service import (
    archive_scheme,
    check_scheme_eligibility,
    create_scheme,
    delete_scheme,
    get_recommended_schemes,
    get_scheme_by_slug_or_id,
    list_recently_viewed,
    list_saved_schemes,
    list_schemes,
    mark_scheme_status,
    publish_scheme,
    record_recently_viewed,
    reject_scheme,
    remove_saved_scheme,
    save_scheme,
    serialize_scheme,
    submit_scheme_for_review,
    update_saved_scheme,
    update_scheme,
    verify_scheme,
)

router = APIRouter(tags=["Schemes, Eligibility & Bookmarks"])
CurrentUserDep = Annotated[dict[str, Any], Depends(get_current_user)]
OptionalUserDep = Annotated[dict[str, Any] | None, Depends(get_optional_current_user)]
CuratorDep = Annotated[dict[str, Any], Depends(require_roles("content_manager", "admin"))]
AdminDep = Annotated[dict[str, Any], Depends(require_roles("admin"))]


@router.get("/schemes", response_model=SchemeListResponse)
async def browse_schemes(
    domain: Annotated[SchemeDomain | None, Query()] = None,
    sub_category: Annotated[str | None, Query()] = None,
    state_code: Annotated[str | None, Query()] = None,
    category: Annotated[str | None, Query()] = None,
    education_level: Annotated[str | None, Query()] = None,
    max_income: Annotated[int | None, Query(ge=0)] = None,
    farmer_only: Annotated[bool | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=120)] = None,
    include_samples: Annotated[bool, Query()] = True,
    sort_by: Annotated[Literal["title", "deadline", "updated_at"], Query()] = "updated_at",
    sort_order: Annotated[Literal["asc", "desc"], Query()] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 12,
) -> SchemeListResponse:
    db = mongodb_manager.get_database()
    return await list_schemes(
        db,
        domain=domain,
        sub_category=sub_category,
        state_code=state_code,
        category=category,
        education_level=education_level,
        max_income=max_income,
        farmer_only=farmer_only,
        q=q,
        include_samples=include_samples,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.get("/cms/schemes", response_model=SchemeListResponse)
async def browse_all_cms_schemes(
    _curator: CuratorDep,
    domain: Annotated[SchemeDomain | None, Query()] = None,
    status_filter: Annotated[SchemeStatus | None, Query(alias="status")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> SchemeListResponse:
    """List schemes across draft, pending_review, published, and archived statuses."""
    db = mongodb_manager.get_database()
    return await list_schemes(
        db,
        domain=domain,
        status_filter=status_filter,
        include_unverified=True,
        page=page,
        page_size=page_size,
    )


@router.get("/schemes/recommendations", response_model=RecommendationListResponse)
async def recommended_schemes(
    current_user: CurrentUserDep,
    limit: int = Query(default=6, ge=1, le=20),
) -> RecommendationListResponse:
    db = mongodb_manager.get_database()
    return await get_recommended_schemes(db, current_user, limit=limit)


@router.get("/schemes/{slug_or_id}", response_model=SchemeResponse)
async def read_scheme_detail(slug_or_id: str) -> SchemeResponse:
    db = mongodb_manager.get_database()
    doc = await get_scheme_by_slug_or_id(db, slug_or_id)
    return serialize_scheme(doc)


@router.post("/schemes/{scheme_id}/check-eligibility", response_model=EligibilityCheckResponse)
async def check_eligibility(
    scheme_id: str,
    current_user: OptionalUserDep,
    payload: EligibilityCheckInput | None = None,
) -> EligibilityCheckResponse:
    db = mongodb_manager.get_database()
    return await check_scheme_eligibility(db, scheme_id, current_user, payload)


@router.post("/schemes", response_model=SchemeResponse, status_code=status.HTTP_201_CREATED)
async def create_new_scheme(
    payload: SchemeCreateRequest,
    curator: CuratorDep,
) -> SchemeResponse:
    db = mongodb_manager.get_database()
    return await create_scheme(db, payload, curator)


@router.put("/schemes/{scheme_id}", response_model=SchemeResponse)
async def update_existing_scheme(
    scheme_id: str,
    payload: SchemeUpdateRequest,
    curator: CuratorDep,
) -> SchemeResponse:
    db = mongodb_manager.get_database()
    return await update_scheme(db, scheme_id, payload, curator)


@router.post("/schemes/{scheme_id}/submit-review", response_model=SchemeResponse)
async def submit_for_review(
    scheme_id: str,
    payload: SchemeWorkflowActionRequest,
    curator: CuratorDep,
) -> SchemeResponse:
    db = mongodb_manager.get_database()
    return await submit_scheme_for_review(db, scheme_id, payload.reason, curator)


@router.post("/schemes/{scheme_id}/verify", response_model=SchemeResponse)
async def verify_scheme_endpoint(
    scheme_id: str,
    payload: SchemeWorkflowActionRequest,
    admin_user: AdminDep,
) -> SchemeResponse:
    db = mongodb_manager.get_database()
    return await verify_scheme(db, scheme_id, payload.reason, admin_user)


@router.post("/schemes/{scheme_id}/reject", response_model=SchemeResponse)
async def reject_scheme_endpoint(
    scheme_id: str,
    payload: SchemeWorkflowActionRequest,
    admin_user: AdminDep,
) -> SchemeResponse:
    db = mongodb_manager.get_database()
    return await reject_scheme(db, scheme_id, payload.reason, admin_user)


@router.post("/schemes/{scheme_id}/mark-status", response_model=SchemeResponse)
async def mark_scheme_lifecycle_status(
    scheme_id: str,
    payload: SchemeStatusTransitionRequest,
    admin_user: AdminDep,
) -> SchemeResponse:
    db = mongodb_manager.get_database()
    return await mark_scheme_status(db, scheme_id, payload.status, payload.reason, admin_user)


@router.post("/schemes/{scheme_id}/publish", response_model=SchemeResponse)
async def approve_and_publish_scheme(
    scheme_id: str,
    payload: SchemeWorkflowActionRequest,
    admin_user: AdminDep,
) -> SchemeResponse:
    db = mongodb_manager.get_database()
    return await publish_scheme(db, scheme_id, payload.reason, admin_user)


@router.post("/schemes/{scheme_id}/archive", response_model=SchemeResponse)
async def archive_existing_scheme(
    scheme_id: str,
    payload: SchemeWorkflowActionRequest,
    admin_user: AdminDep,
) -> SchemeResponse:
    db = mongodb_manager.get_database()
    return await archive_scheme(db, scheme_id, payload.reason, admin_user)


@router.delete("/schemes/{scheme_id}", response_model=MessageResponse)
async def delete_existing_scheme(
    scheme_id: str,
    admin_user: AdminDep,
) -> MessageResponse:
    db = mongodb_manager.get_database()
    await delete_scheme(db, scheme_id, admin_user)
    return MessageResponse(message="Scheme deleted successfully.")


# ==================== SAVED SCHEMES ====================


@router.get("/saved-schemes", response_model=SavedSchemeListResponse)
async def get_saved_schemes(current_user: CurrentUserDep) -> SavedSchemeListResponse:
    db = mongodb_manager.get_database()
    return await list_saved_schemes(db, current_user)


@router.post(
    "/saved-schemes",
    response_model=SavedSchemeItem,
    status_code=status.HTTP_201_CREATED,
)
async def add_saved_scheme(
    payload: SavedSchemeCreateRequest,
    current_user: CurrentUserDep,
) -> SavedSchemeItem:
    db = mongodb_manager.get_database()
    return await save_scheme(db, current_user, payload)


@router.patch("/saved-schemes/{scheme_id}", response_model=SavedSchemeItem)
async def patch_saved_scheme(
    scheme_id: str,
    payload: SavedSchemeUpdateRequest,
    current_user: CurrentUserDep,
) -> SavedSchemeItem:
    db = mongodb_manager.get_database()
    return await update_saved_scheme(db, current_user, scheme_id, payload)


@router.delete("/saved-schemes/{scheme_id}", response_model=MessageResponse)
async def delete_saved_scheme(
    scheme_id: str,
    current_user: CurrentUserDep,
) -> MessageResponse:
    db = mongodb_manager.get_database()
    await remove_saved_scheme(db, current_user, scheme_id)
    return MessageResponse(message="Saved scheme removed.")


# ==================== RECENTLY VIEWED ====================


@router.get("/recently-viewed", response_model=RecentlyViewedListResponse)
async def get_recently_viewed(
    current_user: CurrentUserDep,
    limit: int = Query(default=6, ge=1, le=20),
) -> RecentlyViewedListResponse:
    db = mongodb_manager.get_database()
    return await list_recently_viewed(db, current_user, limit=limit)


@router.post("/recently-viewed/{scheme_id}", response_model=MessageResponse)
async def track_recently_viewed(
    scheme_id: str,
    current_user: CurrentUserDep,
) -> MessageResponse:
    db = mongodb_manager.get_database()
    await record_recently_viewed(db, current_user, scheme_id)
    return MessageResponse(message="View recorded.")
