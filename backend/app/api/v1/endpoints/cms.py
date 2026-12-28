"""Phase 3 CMS & Document Processing APIs (/api/v1/cms/* and /api/v1/admin/allowlist)."""

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.api.deps import require_roles
from app.core.config import Settings, get_settings
from app.database.mongodb import mongodb_manager
from app.modules.rag.ingestion import ingest_verified_document
from app.schemas.auth import MessageResponse
from app.schemas.rag import DocumentIngestResponse
from app.schemas.cms import (
    AllowlistEntryCreateRequest,
    AllowlistEntryResponse,
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentProcessingStatus,
    DocumentResponse,
    DocumentVerifyRequest,
    SourceCreateRequest,
    SourceListResponse,
    SourceResponse,
    SourceVerificationStatus,
    SourceVerifyRequest,
)
from app.schemas.scheme import SchemeDomain
from app.services.document_service import (
    delete_document,
    get_document_detail,
    list_documents,
    upload_pdf_document,
    verify_document,
)
from app.services.source_service import (
    add_allowlist_entry,
    create_source_record,
    list_allowlist,
    list_sources,
    verify_source_record,
)

router = APIRouter(tags=["Content Management, Sources & Documents"])
CuratorDep = Annotated[dict[str, Any], Depends(require_roles("content_manager", "admin"))]
AdminDep = Annotated[dict[str, Any], Depends(require_roles("admin"))]
SettingsDep = Annotated[Settings, Depends(get_settings)]


# ==================== OFFICIAL DOMAIN ALLOWLIST ====================


@router.get("/cms/allowlist", response_model=list[AllowlistEntryResponse])
async def get_allowlist(_curator: CuratorDep) -> list[AllowlistEntryResponse]:
    db = mongodb_manager.get_database()
    return await list_allowlist(db)


@router.post(
    "/admin/allowlist",
    response_model=AllowlistEntryResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_allowlist_entry(
    payload: AllowlistEntryCreateRequest,
    admin_user: AdminDep,
) -> AllowlistEntryResponse:
    db = mongodb_manager.get_database()
    return await add_allowlist_entry(db, payload, admin_user)


# ==================== SOURCE MANAGEMENT ====================


@router.get("/cms/sources", response_model=SourceListResponse)
async def get_sources(
    _curator: CuratorDep,
    domain: Annotated[SchemeDomain | None, Query()] = None,
    verification_status: Annotated[SourceVerificationStatus | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> SourceListResponse:
    db = mongodb_manager.get_database()
    return await list_sources(
        db,
        domain=domain,
        verification_status=verification_status,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/cms/sources",
    response_model=SourceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_source(
    payload: SourceCreateRequest,
    curator: CuratorDep,
) -> SourceResponse:
    db = mongodb_manager.get_database()
    return await create_source_record(db, payload, curator)


@router.patch("/cms/sources/{source_id}/verify", response_model=SourceResponse)
async def verify_source(
    source_id: str,
    payload: SourceVerifyRequest,
    admin_user: AdminDep,
) -> SourceResponse:
    db = mongodb_manager.get_database()
    return await verify_source_record(db, source_id, payload, admin_user)


# ==================== PRIVATE PDF DOCUMENT PROCESSING ====================


@router.post(
    "/cms/documents/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    curator: CuratorDep,
    settings: SettingsDep,
    file: Annotated[UploadFile, File(...)],
    title: Annotated[str, Form(min_length=2, max_length=200)],
    domain: Annotated[SchemeDomain, Form()],
    source_organization: Annotated[str, Form(min_length=2, max_length=200)],
    state_code: Annotated[str, Form(min_length=2, max_length=10)] = "MH",
    source_url: Annotated[str | None, Form()] = None,
    scheme_id: Annotated[str | None, Form()] = None,
    document_version: Annotated[str, Form(min_length=1, max_length=50)] = "1.0",
    publication_date: Annotated[datetime | None, Form()] = None,
) -> DocumentResponse:
    db = mongodb_manager.get_database()
    return await upload_pdf_document(
        db,
        file=file,
        title=title,
        domain=domain,
        state_code=state_code,
        source_organization=source_organization,
        source_url=source_url.strip() if source_url and source_url.strip() else None,
        scheme_id=scheme_id.strip() if scheme_id and scheme_id.strip() else None,
        document_version=document_version,
        publication_date=publication_date,
        actor=curator,
        settings=settings,
    )


@router.get("/cms/documents", response_model=DocumentListResponse)
async def get_documents(
    _curator: CuratorDep,
    domain: Annotated[SchemeDomain | None, Query()] = None,
    processing_status: Annotated[DocumentProcessingStatus | None, Query()] = None,
    verification_status: Annotated[SourceVerificationStatus | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> DocumentListResponse:
    db = mongodb_manager.get_database()
    return await list_documents(
        db,
        domain=domain,
        processing_status=processing_status,
        verification_status=verification_status,
        page=page,
        page_size=page_size,
    )


@router.get("/cms/documents/{doc_id}", response_model=DocumentDetailResponse)
async def read_document(doc_id: str, _curator: CuratorDep) -> DocumentDetailResponse:
    """Private document metadata + extracted text (restricted to Content Managers & Admins)."""
    db = mongodb_manager.get_database()
    return await get_document_detail(db, doc_id)


@router.patch("/cms/documents/{doc_id}/verify", response_model=DocumentResponse)
async def verify_uploaded_document(
    doc_id: str,
    payload: DocumentVerifyRequest,
    admin_user: AdminDep,
) -> DocumentResponse:
    db = mongodb_manager.get_database()
    return await verify_document(db, doc_id, payload, admin_user)


@router.post("/cms/documents/{doc_id}/ingest", response_model=DocumentIngestResponse)
async def ingest_document_to_rag(
    doc_id: str,
    curator: CuratorDep,
    settings: SettingsDep,
) -> DocumentIngestResponse:
    """Ingest a verified PDF document into the RAG vector/keyword knowledge base."""
    db = mongodb_manager.get_database()
    result = await ingest_verified_document(db, doc_id=doc_id, actor=curator, settings=settings)
    return DocumentIngestResponse(**result)


@router.delete("/cms/documents/{doc_id}", response_model=MessageResponse)
async def delete_uploaded_document(
    doc_id: str,
    admin_user: AdminDep,
) -> MessageResponse:
    db = mongodb_manager.get_database()
    await delete_document(db, doc_id, admin_user)
    return MessageResponse(message="Private PDF document deleted successfully.")
