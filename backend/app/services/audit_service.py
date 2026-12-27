"""Immutable audit logging service for privileged admin and security actions."""

from datetime import UTC, datetime

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.database.indexes import AUDIT_LOGS_COLLECTION


async def record_audit_log(
    db: AsyncDatabase,
    *,
    actor_id: ObjectId,
    actor_role: str,
    action: str,
    target_collection: str,
    target_id: ObjectId,
    reason: str,
    changes_summary: str,
) -> str:
    """Append an immutable audit log entry and return its inserted ID string."""
    doc = {
        "actor_id": actor_id,
        "actor_role": actor_role,
        "action": action,
        "target_collection": target_collection,
        "target_id": target_id,
        "reason": reason.strip(),
        "changes_summary": changes_summary,
        "created_at": datetime.now(UTC),
    }
    result = await db[AUDIT_LOGS_COLLECTION].insert_one(doc)
    return str(result.inserted_id)
