"""Idempotent MongoDB index initialization using PyMongo Async."""

import logging

from pymongo import ASCENDING, DESCENDING, TEXT, IndexModel
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

logger = logging.getLogger("civicmind.database.indexes")

SOURCE_REGISTRY_COLLECTION = "source_registry"
HEALTH_CHECKS_COLLECTION = "system_health_checks"
USERS_COLLECTION = "users"
REFRESH_TOKENS_COLLECTION = "refresh_tokens"
AUTH_TOKENS_COLLECTION = "auth_tokens"
CITIZEN_PROFILES_COLLECTION = "citizen_profiles"
AUDIT_LOGS_COLLECTION = "audit_logs"
SCHEMES_COLLECTION = "schemes"
SAVED_SCHEMES_COLLECTION = "saved_schemes"
RECENTLY_VIEWED_COLLECTION = "recently_viewed_schemes"


async def ensure_indexes(db: AsyncDatabase) -> dict[str, list[str]]:
    """Create Phase 0 & Phase 1 standard MongoDB indexes safely and idempotently.

    Atlas Vector Search and Atlas Full-Text Search indexes (budgeted to 2 of 3 on M0)
    are managed separately in Phase 3.
    """
    created: dict[str, list[str]] = {}

    index_map: dict[str, list[IndexModel]] = {
        SOURCE_REGISTRY_COLLECTION: [
            IndexModel(
                [("hostname", ASCENDING)],
                name="idx_source_registry_hostname_unique",
                unique=True,
            ),
            IndexModel(
                [("is_active", ASCENDING), ("jurisdiction", ASCENDING)],
                name="idx_source_registry_active_jurisdiction",
            ),
        ],
        HEALTH_CHECKS_COLLECTION: [
            IndexModel(
                [("last_checked_at", ASCENDING)],
                name="idx_system_health_checks_last_checked",
            ),
        ],
        USERS_COLLECTION: [
            IndexModel(
                [("email", ASCENDING)],
                name="idx_users_email_unique",
                unique=True,
            ),
            IndexModel(
                [("role", ASCENDING), ("is_active", ASCENDING)],
                name="idx_users_role_active",
            ),
        ],
        REFRESH_TOKENS_COLLECTION: [
            IndexModel(
                [("token_hash", ASCENDING)],
                name="idx_refresh_tokens_hash_unique",
                unique=True,
            ),
            IndexModel(
                [("token_family_id", ASCENDING)],
                name="idx_refresh_tokens_family",
            ),
            IndexModel(
                [("user_id", ASCENDING)],
                name="idx_refresh_tokens_user",
            ),
            IndexModel(
                [("expires_at", ASCENDING)],
                name="idx_refresh_tokens_ttl",
                expireAfterSeconds=0,
            ),
        ],
        AUTH_TOKENS_COLLECTION: [
            IndexModel(
                [("token_hash", ASCENDING)],
                name="idx_auth_tokens_hash_unique",
                unique=True,
            ),
            IndexModel(
                [("user_id", ASCENDING), ("purpose", ASCENDING)],
                name="idx_auth_tokens_user_purpose",
            ),
            IndexModel(
                [("expires_at", ASCENDING)],
                name="idx_auth_tokens_ttl",
                expireAfterSeconds=0,
            ),
        ],
        CITIZEN_PROFILES_COLLECTION: [
            IndexModel(
                [("user_id", ASCENDING)],
                name="idx_citizen_profiles_user_unique",
                unique=True,
            ),
            IndexModel(
                [("state_code", ASCENDING), ("district", ASCENDING)],
                name="idx_citizen_profiles_state_district",
            ),
        ],
        AUDIT_LOGS_COLLECTION: [
            IndexModel(
                [("created_at", DESCENDING)],
                name="idx_audit_logs_created_desc",
            ),
            IndexModel(
                [("actor_id", ASCENDING), ("created_at", DESCENDING)],
                name="idx_audit_logs_actor_created",
            ),
        ],
        SCHEMES_COLLECTION: [
            IndexModel(
                [("slug", ASCENDING)],
                name="idx_schemes_slug_unique",
                unique=True,
            ),
            IndexModel(
                [
                    ("domain", ASCENDING),
                    ("status", ASCENDING),
                    ("state_code", ASCENDING),
                    ("is_sample_record", ASCENDING),
                ],
                name="idx_schemes_domain_status_state_sample",
            ),
            IndexModel(
                [
                    ("domain", ASCENDING),
                    ("sub_category", ASCENDING),
                    ("status", ASCENDING),
                ],
                name="idx_schemes_domain_subcategory_status_v2",
            ),
            IndexModel(
                [("status", ASCENDING), ("updated_at", DESCENDING)],
                name="idx_schemes_status_updated",
            ),
            IndexModel([("deadline", ASCENDING)], name="idx_schemes_deadline"),
            IndexModel(
                [
                    ("title.en", TEXT),
                    ("title.mr", TEXT),
                    ("summary.en", TEXT),
                    ("summary.mr", TEXT),
                    ("tags", TEXT),
                ],
                name="idx_schemes_text_search",
            ),
        ],
        SAVED_SCHEMES_COLLECTION: [
            IndexModel(
                [("user_id", ASCENDING), ("scheme_id", ASCENDING)],
                name="idx_saved_schemes_user_scheme_unique",
                unique=True,
            ),
            IndexModel(
                [("user_id", ASCENDING), ("updated_at", DESCENDING)],
                name="idx_saved_schemes_user_updated",
            ),
        ],
        RECENTLY_VIEWED_COLLECTION: [
            IndexModel(
                [("user_id", ASCENDING), ("scheme_id", ASCENDING)],
                name="idx_recently_viewed_user_scheme_unique",
                unique=True,
            ),
            IndexModel(
                [("user_id", ASCENDING), ("viewed_at", DESCENDING)],
                name="idx_recently_viewed_user_viewed_desc",
            ),
        ],
    }

    try:
        for collection_name, models in index_map.items():
            created[collection_name] = await db[collection_name].create_indexes(models)
        logger.info("MongoDB indexes verified for %d collections.", len(created))
        return created
    except PyMongoError as exc:
        logger.error("Failed to ensure MongoDB indexes: %s", exc)
        raise
