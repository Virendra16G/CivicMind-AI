"""Tests for Phase 0 MongoDB index initialization and official domain allowlist seeding."""

import pytest

from app.core.config import get_settings
from app.database.indexes import (
    HEALTH_CHECKS_COLLECTION,
    SOURCE_REGISTRY_COLLECTION,
    ensure_indexes,
)
from app.database.mongodb import mongodb_manager
from app.database.seed import load_official_domains_seed, seed_official_domains


@pytest.fixture
async def db():
    """Connect to MongoDB via AsyncMongoClient and yield database handle."""
    settings = get_settings()
    connected = await mongodb_manager.connect(settings)
    assert connected is True, "MongoDB must be running for database init tests."
    yield mongodb_manager.get_database()
    await mongodb_manager.disconnect()


def test_official_domains_seed_file_is_valid():
    entries = load_official_domains_seed()
    assert len(entries) >= 10
    hostnames = {entry["hostname"] for entry in entries}
    assert "mahadbt.maharashtra.gov.in" in hostnames
    assert "krishi.maharashtra.gov.in" in hostnames
    assert "myscheme.gov.in" in hostnames
    assert all("*" not in h and "/" not in h for h in hostnames)


async def test_ensure_indexes_is_idempotent(db):
    first = await ensure_indexes(db)
    second = await ensure_indexes(db)

    assert "idx_source_registry_hostname_unique" in first[SOURCE_REGISTRY_COLLECTION]
    assert "idx_source_registry_active_jurisdiction" in first[SOURCE_REGISTRY_COLLECTION]
    assert "idx_system_health_checks_last_checked" in first[HEALTH_CHECKS_COLLECTION]
    assert first == second

    index_info = await db[SOURCE_REGISTRY_COLLECTION].index_information()
    assert "idx_source_registry_hostname_unique" in index_info
    assert index_info["idx_source_registry_hostname_unique"]["unique"] is True


async def test_seed_official_domains_is_idempotent(db):
    await ensure_indexes(db)
    await seed_official_domains(db)
    second_inserted = await seed_official_domains(db)

    # Second run must not insert duplicates
    assert second_inserted == 0
    doc = await db[SOURCE_REGISTRY_COLLECTION].find_one(
        {"hostname": "mahadbt.maharashtra.gov.in"}
    )
    assert doc is not None
    assert doc["jurisdiction"] == "MH"
    assert doc["trust_tier"] == "tier_1_official"
