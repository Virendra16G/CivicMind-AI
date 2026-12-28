"""Phase 3 tests: Admin overview, full verification workflow, source allowlist, PDF upload."""

from pathlib import Path

import pytest
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from app.core.config import get_settings
from app.core.rate_limit import auth_rate_limiter
from app.database.indexes import (
    AUDIT_LOGS_COLLECTION,
    AUTH_TOKENS_COLLECTION,
    DOCUMENTS_COLLECTION,
    REFRESH_TOKENS_COLLECTION,
    SCHEMES_COLLECTION,
    SOURCES_COLLECTION,
    USERS_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.database.seed import seed_official_domains
from app.main import app

P3_CIT = "p3_citizen@example.com"
P3_CM = "p3_cm@example.com"
P3_ADMIN = "p3_admin@example.com"
P3_SLUG = "phase3-full-workflow-scheme"


def _build_minimal_valid_pdf(text: str = "CivicMind Maharashtra GR Test 2026") -> bytes:
    """Construct a tiny standards-compliant 1-page PDF containing extractable text."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
        ),
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        (
            f"5 0 obj << /Length {len(stream)} >> stream\n".encode("latin-1")
            + stream
            + b"\nendstream endobj\n"
        ),
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    trailer = (
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    )
    buf.extend(trailer.encode("latin-1"))
    return bytes(buf)


@pytest.fixture
async def p3_env():
    settings = get_settings()
    auth_rate_limiter.reset()
    await mongodb_manager.connect(settings)
    db = mongodb_manager.get_database()
    await ensure_indexes(db)
    await seed_official_domains(db)

    async def _cleanup():
        await db[SCHEMES_COLLECTION].delete_many({"slug": P3_SLUG})
        await db[SOURCES_COLLECTION].delete_many(
            {"source_organization": {"$regex": "^Phase3 Test"}}
        )
        old_docs = await db[DOCUMENTS_COLLECTION].find(
            {"source_organization": {"$regex": "^Phase3 Test"}}
        ).to_list(length=20)
        for d in old_docs:
            if d.get("storage_path"):
                Path(d["storage_path"]).unlink(missing_ok=True)
        await db[DOCUMENTS_COLLECTION].delete_many(
            {"source_organization": {"$regex": "^Phase3 Test"}}
        )
        for email in (P3_CIT, P3_CM, P3_ADMIN):
            doc = await db[USERS_COLLECTION].find_one({"email": email})
            if doc:
                uid = doc["_id"]
                await db[REFRESH_TOKENS_COLLECTION].delete_many({"user_id": uid})
                await db[AUTH_TOKENS_COLLECTION].delete_many({"user_id": uid})
                await db[AUDIT_LOGS_COLLECTION].delete_many({"actor_id": uid})
                await db[USERS_COLLECTION].delete_one({"_id": uid})

    await _cleanup()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        for email, role in ((P3_CIT, "citizen"), (P3_CM, "content_manager"), (P3_ADMIN, "admin")):
            reg = await ac.post(
                "/api/v1/auth/register",
                json={"full_name": f"P3 {role}", "email": email, "password": "Password123"},
            )
            await db[USERS_COLLECTION].update_one(
                {"_id": ObjectId(reg.json()["user"]["id"])},
                {"$set": {"role": role, "is_verified": True}},
            )

        headers = {}
        for key, email in (("cit", P3_CIT), ("cm", P3_CM), ("admin", P3_ADMIN)):
            login = await ac.post(
                "/api/v1/auth/login",
                headers={"X-Client-Type": "mobile"},
                json={"email": email, "password": "Password123"},
            )
            headers[key] = {"Authorization": f"Bearer {login.json()['access_token']}"}
        yield ac, headers, db

    await _cleanup()
    auth_rate_limiter.reset()
    await mongodb_manager.disconnect()


async def test_admin_overview_and_full_verification_workflow(p3_env):
    client, h, _db = p3_env

    # Citizen blocked from admin overview -> 403
    assert (await client.get("/api/v1/admin/overview", headers=h["cit"])).status_code == 403
    ov = await client.get("/api/v1/admin/overview", headers=h["admin"])
    assert ov.status_code == 200
    assert ov.json()["allowlisted_domains"] >= 10

    # Content Manager creates Draft -> Submits for Review
    created = await client.post(
        "/api/v1/schemes",
        headers=h["cm"],
        json={
            "slug": P3_SLUG,
            "domain": "agriculture",
            "sub_category": "irrigation_subsidy",
            "level": "state",
            "state_code": "MH",
            "is_sample_record": False,
            "department": {"en": "Krishi Vibhag", "mr": "कृषी विभाग"},
            "title": {"en": "Phase3 Workflow Scheme", "mr": "टप्पा ३ कार्यप्रवाह योजना"},
            "summary": {"en": "Workflow verification test.", "mr": "चाचणी."},
            "official_url": "https://krishi.maharashtra.gov.in/",
            "status": "draft",
        },
    )
    assert created.status_code == 201
    sid = created.json()["id"]

    sub = await client.post(
        f"/api/v1/schemes/{sid}/submit-review",
        headers=h["cm"],
        json={"reason": "Ready for reviewer verification"},
    )
    assert sub.status_code == 200
    assert sub.json()["status"] == "pending_review"

    # Content Manager cannot verify or reject -> 403
    assert (
        await client.post(
            f"/api/v1/schemes/{sid}/verify",
            headers=h["cm"],
            json={"reason": "Unauthorized verify"},
        )
    ).status_code == 403

    # Admin verifies -> Verified -> Publishes -> Published -> Marks needs_reverification -> Rejects
    ver = await client.post(
        f"/api/v1/schemes/{sid}/verify",
        headers=h["admin"],
        json={"reason": "Checked official Maharashtra GR"},
    )
    assert ver.status_code == 200
    assert ver.json()["status"] == "verified"

    pub = await client.post(
        f"/api/v1/schemes/{sid}/publish",
        headers=h["admin"],
        json={"reason": "Approved for citizen visibility"},
    )
    assert pub.status_code == 200
    assert pub.json()["status"] == "published"

    reverify = await client.post(
        f"/api/v1/schemes/{sid}/mark-status",
        headers=h["admin"],
        json={"status": "needs_reverification", "reason": "Annual GR review due"},
    )
    assert reverify.status_code == 200
    assert reverify.json()["status"] == "needs_reverification"

    rej = await client.post(
        f"/api/v1/schemes/{sid}/reject",
        headers=h["admin"],
        json={"reason": "Missing updated circular date"},
    )
    assert rej.status_code == 200
    assert rej.json()["status"] == "rejected"


async def test_source_management_does_not_trust_gov_suffix_alone(p3_env):
    client, h, _db = p3_env

    # Allowlisted hostname gets allowlisted_official, still pending_review until human verifies
    s1 = await client.post(
        "/api/v1/cms/sources",
        headers=h["cm"],
        json={
            "source_url": "https://mahadbt.maharashtra.gov.in/SchemeData/test",
            "source_organization": "Phase3 Test MahaDBT",
            "domain": "scholarship",
            "document_version": "2026.1",
        },
    )
    assert s1.status_code == 201
    assert s1.json()["official_domain_status"] == "allowlisted_official"
    assert s1.json()["verification_status"] == "pending_review"

    # Unlisted .gov.in hostname is NEVER auto-marked allowlisted_official
    s2 = await client.post(
        "/api/v1/cms/sources",
        headers=h["cm"],
        json={
            "source_url": "https://unlisted-random-portal.gov.in/notice",
            "source_organization": "Phase3 Test Unlisted",
            "domain": "welfare",
            "document_version": "1.0",
        },
    )
    assert s2.status_code == 201
    assert s2.json()["official_domain_status"] == "unlisted_domain"
    assert s2.json()["verification_status"] == "pending_review"

    # Admin human verification marks source verified
    ver = await client.patch(
        f"/api/v1/cms/sources/{s1.json()['id']}/verify",
        headers=h["admin"],
        json={"verification_status": "verified", "reason": "Confirmed official MahaDBT circular"},
    )
    assert ver.status_code == 200
    assert ver.json()["verification_status"] == "verified"
    assert ver.json()["last_verified_at"] is not None


async def test_pdf_upload_validation_extraction_privacy_and_deletion(p3_env):
    client, h, db = p3_env
    pdf_bytes = _build_minimal_valid_pdf("CivicMind Maharashtra GR Test 2026")

    # Fake PDF (wrong magic bytes) rejected with 400
    fake = await client.post(
        "/api/v1/cms/documents/upload",
        headers=h["cm"],
        files={"file": ("fake.pdf", b"<html>not a pdf</html>", "application/pdf")},
        data={
            "title": "Fake PDF",
            "domain": "scholarship",
            "source_organization": "Phase3 Test Fake",
        },
    )
    assert fake.status_code == 400

    # Valid PDF upload succeeds, extracts text, computes SHA-256
    up = await client.post(
        "/api/v1/cms/documents/upload",
        headers=h["cm"],
        files={"file": ("gr_test_2026.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": "Maharashtra GR Test 2026",
            "domain": "scholarship",
            "state_code": "MH",
            "source_organization": "Phase3 Test Directorate",
            "source_url": "https://gr.maharashtra.gov.in/test.pdf",
            "document_version": "2026.1",
        },
    )
    assert up.status_code == 201
    doc_data = up.json()
    doc_id = doc_data["id"]
    assert doc_data["processing_status"] == "extracted"
    assert doc_data["page_count"] == 1
    assert "CivicMind Maharashtra GR Test 2026" in (doc_data["extracted_text_preview"] or "")
    assert doc_data["official_domain_status"] == "allowlisted_official"

    # Duplicate PDF upload rejected with 409
    dup = await client.post(
        "/api/v1/cms/documents/upload",
        headers=h["cm"],
        files={"file": ("gr_copy.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": "Duplicate GR",
            "domain": "scholarship",
            "source_organization": "Phase3 Test Directorate",
        },
    )
    assert dup.status_code == 409

    # Citizen cannot access private documents -> 403
    assert (await client.get("/api/v1/cms/documents", headers=h["cit"])).status_code == 403
    assert (
        await client.get(f"/api/v1/cms/documents/{doc_id}", headers=h["cit"])
    ).status_code == 403

    # Content Manager can read extracted text detail
    detail = await client.get(f"/api/v1/cms/documents/{doc_id}", headers=h["cm"])
    assert detail.status_code == 200
    assert "CivicMind Maharashtra GR Test 2026" in detail.json()["extracted_text"]

    # Admin verifies & deletes document (private file removed from disk)
    ver = await client.patch(
        f"/api/v1/cms/documents/{doc_id}/verify",
        headers=h["admin"],
        json={"verification_status": "verified", "reason": "Verified official GR PDF"},
    )
    assert ver.status_code == 200

    raw_doc = await db[DOCUMENTS_COLLECTION].find_one({"_id": ObjectId(doc_id)})
    stored_path = Path(raw_doc["storage_path"])
    assert stored_path.exists()

    deleted = await client.delete(f"/api/v1/cms/documents/{doc_id}", headers=h["admin"])
    assert deleted.status_code == 200
    assert not stored_path.exists()
