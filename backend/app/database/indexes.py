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
DOCUMENTS_COLLECTION = "documents"
SOURCES_COLLECTION = "sources"
DOCUMENT_CHUNKS_COLLECTION = "document_chunks"
CHAT_SESSIONS_COLLECTION = "chat_sessions"
CHAT_MESSAGES_COLLECTION = "chat_messages"
AI_TELEMETRY_COLLECTION = "ai_telemetry_logs"
METASEARCH_CACHE_COLLECTION = "metasearch_cache"
METASEARCH_QUEUE_COLLECTION = "metasearch_review_queue"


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
        DOCUMENTS_COLLECTION: [
            IndexModel(
                [("content_hash", ASCENDING)],
                name="idx_documents_content_hash_unique",
                unique=True,
            ),
            IndexModel(
                [("domain", ASCENDING), ("processing_status", ASCENDING)],
                name="idx_documents_domain_processing",
            ),
            IndexModel(
                [("verification_status", ASCENDING), ("created_at", DESCENDING)],
                name="idx_documents_verification_created",
            ),
            IndexModel([("scheme_id", ASCENDING)], name="idx_documents_scheme_id"),
        ],
        SOURCES_COLLECTION: [
            IndexModel(
                [("source_url", ASCENDING), ("document_version", ASCENDING)],
                name="idx_sources_url_version_unique",
                unique=True,
            ),
            IndexModel(
                [("verification_status", ASCENDING), ("updated_at", DESCENDING)],
                name="idx_sources_verification_updated",
            ),
            IndexModel([("source_hostname", ASCENDING)], name="idx_sources_hostname"),
        ],
        DOCUMENT_CHUNKS_COLLECTION: [
            IndexModel(
                [("document_id", ASCENDING), ("chunk_index", ASCENDING)],
                name="idx_chunks_doc_index_unique",
                unique=True,
            ),
            IndexModel(
                [
                    ("domain", ASCENDING),
                    ("state_code", ASCENDING),
                    ("verification_status", ASCENDING),
                ],
                name="idx_chunks_domain_state_verified",
            ),
            IndexModel([("chunk_hash", ASCENDING)], name="idx_chunks_hash"),
        ],
        CHAT_SESSIONS_COLLECTION: [
            IndexModel(
                [("user_id", ASCENDING), ("updated_at", DESCENDING)],
                name="idx_chat_sessions_user_updated",
            ),
        ],
        CHAT_MESSAGES_COLLECTION: [
            IndexModel(
                [("session_id", ASCENDING), ("created_at", ASCENDING)],
                name="idx_chat_messages_session_created",
            ),
            IndexModel([("user_id", ASCENDING)], name="idx_chat_messages_user"),
        ],
        AI_TELEMETRY_COLLECTION: [
            IndexModel(
                [("abstained", ASCENDING), ("created_at", DESCENDING)],
                name="idx_ai_telemetry_abstained_created",
            ),
        ],
        METASEARCH_CACHE_COLLECTION: [
            IndexModel(
                [("query_hash", ASCENDING)],
                name="idx_metasearch_cache_hash_unique",
                unique=True,
            ),
            IndexModel(
                [("expires_at", ASCENDING)],
                name="idx_metasearch_cache_ttl",
                expireAfterSeconds=0,
            ),
        ],
        METASEARCH_QUEUE_COLLECTION: [
            IndexModel(
                [("canonical_url", ASCENDING)],
                name="idx_metasearch_queue_url_unique",
                unique=True,
            ),
            IndexModel(
                [("review_status", ASCENDING), ("created_at", DESCENDING)],
                name="idx_metasearch_queue_status_created",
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
