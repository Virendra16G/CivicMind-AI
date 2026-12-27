"""Idempotent seed loader for the curated official government domain allowlist."""

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.database.indexes import SOURCE_REGISTRY_COLLECTION

logger = logging.getLogger("civicmind.database.seed")

DEFAULT_ALLOWLIST_PATH = Path(__file__).parent / "seeds" / "official_domains.yaml"


def load_official_domains_seed(
    seed_path: Path = DEFAULT_ALLOWLIST_PATH,
) -> list[dict[str, Any]]:
    """Load and validate the official government domain allowlist YAML file."""
    if not seed_path.exists():
        raise FileNotFoundError(f"Official domain seed file not found: {seed_path}")

    with seed_path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}

    entries = payload.get("domains", [])
    if not isinstance(entries, list) or not entries:
        raise ValueError("official_domains.yaml must contain a non-empty 'domains' list.")

    seen_hosts: set[str] = set()
    validated: list[dict[str, Any]] = []
    for entry in entries:
        hostname = str(entry.get("hostname", "")).strip().lower()
        if not hostname or "*" in hostname or "/" in hostname or " " in hostname:
            raise ValueError(f"Invalid allowlist hostname entry: {hostname!r}")
        if hostname in seen_hosts:
            raise ValueError(f"Duplicate allowlist hostname entry: {hostname!r}")
        seen_hosts.add(hostname)
        validated.append(
            {
                "hostname": hostname,
                "organization_name": str(entry["organization_name"]).strip(),
                "jurisdiction": str(entry["jurisdiction"]).strip().upper(),
                "domains": list(entry.get("domains", [])),
                "trust_tier": str(entry.get("trust_tier", "tier_1_official")).strip(),
                "is_active": bool(entry.get("is_active", True)),
                "notes": str(entry.get("notes", "")).strip(),
            }
        )

    return validated


async def seed_official_domains(
    db: AsyncDatabase,
    seed_path: Path = DEFAULT_ALLOWLIST_PATH,
) -> int:
    """Idempotently insert missing allowlisted official domains into source_registry.

    Uses $setOnInsert so existing curator/admin modifications are preserved.
    Returns the number of newly inserted entries.
    """
    entries = load_official_domains_seed(seed_path)
    collection = db[SOURCE_REGISTRY_COLLECTION]
    now = datetime.now(UTC)
    inserted_count = 0

    try:
        for entry in entries:
            result = await collection.update_one(
                {"hostname": entry["hostname"]},
                {
                    "$setOnInsert": {
                        **entry,
                        "last_verified_at": None,
                        "created_at": now,
                        "updated_at": now,
                    }
                },
                upsert=True,
            )
            if result.upserted_id is not None:
                inserted_count += 1

        logger.info(
            "Official domain allowlist verified (%d total configured, %d newly seeded).",
            len(entries),
            inserted_count,
        )
        return inserted_count
    except PyMongoError as exc:
        logger.error("Failed to seed official domain allowlist: %s", exc)
        raise
