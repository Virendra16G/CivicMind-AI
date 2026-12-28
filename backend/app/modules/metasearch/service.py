"""Metasearch orchestration: fan-out, dedup, date extraction, trust ranking & TTL cache."""

import asyncio
import hashlib
import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import Settings
from app.database.indexes import METASEARCH_CACHE_COLLECTION
from app.modules.metasearch.classifier import classify_search_query
from app.modules.metasearch.providers import (
    RawSearchResult,
    SearchProvider,
    build_active_providers,
)
from app.modules.metasearch.validator import (
    canonicalize_url,
    classify_source_trust,
    validate_redirects,
)
from app.modules.rag.ingestion import detect_language
from app.schemas.metasearch import (
    MetasearchQueryRequest,
    MetasearchQueryResponse,
    MetasearchResultItem,
    TrustTier,
)

logger = logging.getLogger("civicmind.metasearch")

_ISO_DATE_RE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
_DMY_DATE_RE = re.compile(r"\b(\d{1,2}[/-]\d{1,2}[/-]20\d{2})\b")
_YEAR_RE = re.compile(r"\b(202[0-9])\b")

_TRUST_WEIGHT: dict[TrustTier, float] = {
    "verified_official_source": 1.0,
    "recognized_institutional_source": 0.72,
    "general_information_source": 0.25,
    "unverified_source": 0.0,
}


def extract_publication_date(raw_date: str | None, text: str) -> str | None:
    """Extract an ISO or readable publication/update date from metadata or snippet."""
    for candidate in (raw_date or "", text):
        if not candidate:
            continue
        m_iso = _ISO_DATE_RE.search(candidate)
        if m_iso:
            return m_iso.group(1)
        m_dmy = _DMY_DATE_RE.search(candidate)
        if m_dmy:
            return m_dmy.group(1)
    m_year = _YEAR_RE.search(text)
    return m_year.group(1) if m_year else None


def _freshness_score(pub_date: str | None) -> float:
    if not pub_date:
        return 0.3
    current_year = datetime.now(UTC).year
    m = _YEAR_RE.search(pub_date)
    if not m:
        return 0.3
    year = int(m.group(1))
    if year >= current_year:
        return 1.0
    if year == current_year - 1:
        return 0.75
    if year == current_year - 2:
        return 0.45
    return 0.15


async def run_metasearch(
    db: AsyncDatabase,
    *,
    payload: MetasearchQueryRequest,
    settings: Settings,
    providers_override: list[SearchProvider] | None = None,
    check_redirects: bool = False,
) -> MetasearchQueryResponse:
    """Orchestrate multi-provider search with dedup, trust classification & MongoDB TTL cache."""
    domain, intent, detected_lang = classify_search_query(payload.query, payload.domain)
    lang = payload.language or ("mr" if detected_lang == "mr" else "en")

    normalized_key = f"{payload.query.strip().lower()}|{domain}|{lang}|{payload.max_results}"
    query_hash = hashlib.sha256(normalized_key.encode("utf-8")).hexdigest()

    if not payload.bypass_cache and providers_override is None:
        cached_doc = await db[METASEARCH_CACHE_COLLECTION].find_one({"query_hash": query_hash})
        if cached_doc is not None:
            return MetasearchQueryResponse(
                query=payload.query,
                classified_domain=domain,
                classified_intent=intent,
                detected_language=lang,
                cached=True,
                providers_queried=cached_doc.get("providers_queried", []),
                provider_errors=cached_doc.get("provider_errors", []),
                official_and_institutional_results=[
                    MetasearchResultItem(**r)
                    for r in cached_doc.get("official_and_institutional_results", [])
                ],
                general_and_unverified_results=[
                    MetasearchResultItem(**r)
                    for r in cached_doc.get("general_and_unverified_results", [])
                ],
            )

    providers = (
        providers_override
        if providers_override is not None
        else build_active_providers(settings)
    )
    providers_queried = [p.name for p in providers]
    provider_errors: list[str] = []

    raw_batches = await asyncio.gather(
        *[
            p.search(payload.query, language=lang, max_results=payload.max_results)
            for p in providers
        ],
        return_exceptions=True,
    )

    merged_by_canonical: dict[str, dict[str, Any]] = {}
    for provider, batch in zip(providers, raw_batches, strict=False):
        if isinstance(batch, Exception):
            msg = f"{provider.name}: {type(batch).__name__}"
            logger.warning("Metasearch provider failed (%s): %s", provider.name, batch)
            provider_errors.append(msg)
            continue

        for item in batch:
            assert isinstance(item, RawSearchResult)
            canonical, hostname = canonicalize_url(item.url)
            if not canonical or not hostname:
                continue

            pub_date = extract_publication_date(
                item.published_date, f"{item.title} {item.snippet}"
            )
            if canonical not in merged_by_canonical:
                merged_by_canonical[canonical] = {
                    "title": item.title.strip(),
                    "url": item.url.strip(),
                    "canonical_url": canonical,
                    "hostname": hostname,
                    "snippet": item.snippet.strip(),
                    "published_date": pub_date,
                    "best_rank": item.rank,
                    "found_by": [provider.name],
                }
            else:
                entry = merged_by_canonical[canonical]
                if provider.name not in entry["found_by"]:
                    entry["found_by"].append(provider.name)
                if len(item.snippet.strip()) > len(entry["snippet"]):
                    entry["snippet"] = item.snippet.strip()
                if not entry["published_date"] and pub_date:
                    entry["published_date"] = pub_date
                entry["best_rank"] = min(entry["best_rank"], item.rank)

    official_bucket: list[MetasearchResultItem] = []
    general_bucket: list[MetasearchResultItem] = []

    for entry in merged_by_canonical.values():
        resolved_url = entry["url"]
        redirect_warning: str | None = None
        eval_canonical = entry["canonical_url"]
        eval_host = entry["hostname"]

        if check_redirects:
            resolved_url, redirect_warning = await validate_redirects(entry["url"])
            r_canon, r_host = canonicalize_url(resolved_url)
            if r_canon and r_host:
                eval_canonical = r_canon
                eval_host = r_host

        trust_tier, trust_label, last_verified_at = await classify_source_trust(
            db,
            canonical_url=eval_canonical,
            hostname=eval_host,
            title=entry["title"],
            snippet=entry["snippet"],
            redirect_warning=redirect_warning,
        )

        rank_rel = max(0.1, 1.0 - (entry["best_rank"] - 1) * 0.08)
        agreement = min(1.0, len(entry["found_by"]) / max(1, len(providers)))
        freshness = _freshness_score(entry["published_date"])
        final_score = round(
            0.40 * rank_rel
            + 0.35 * _TRUST_WEIGHT[trust_tier]
            + 0.15 * agreement
            + 0.10 * freshness,
            4,
        )

        result_item = MetasearchResultItem(
            title=entry["title"],
            url=entry["url"],
            canonical_url=entry["canonical_url"],
            resolved_url=resolved_url,
            hostname=eval_host,
            snippet=entry["snippet"],
            published_date=entry["published_date"],
            detected_language=detect_language(f"{entry['title']} {entry['snippet']}"),
            trust_tier=trust_tier,
            trust_label=trust_label,
            last_verified_at=last_verified_at,  # type: ignore[arg-type]
            relevance_score=final_score,
            found_by=entry["found_by"],
            redirect_warning=redirect_warning,
        )

        if trust_tier in {"verified_official_source", "recognized_institutional_source"}:
            official_bucket.append(result_item)
        else:
            general_bucket.append(result_item)

    official_bucket.sort(key=lambda r: r.relevance_score, reverse=True)
    general_bucket.sort(key=lambda r: r.relevance_score, reverse=True)

    # Cache non-empty responses in MongoDB with TTL
    if (official_bucket or general_bucket) and providers_override is None:
        now = datetime.now(UTC)
        await db[METASEARCH_CACHE_COLLECTION].update_one(
            {"query_hash": query_hash},
            {
                "$set": {
                    "raw_query": payload.query,
                    "domain": domain,
                    "providers_queried": providers_queried,
                    "provider_errors": provider_errors,
                    "official_and_institutional_results": [
                        r.model_dump(mode="json") for r in official_bucket
                    ],
                    "general_and_unverified_results": [
                        r.model_dump(mode="json") for r in general_bucket
                    ],
                    "expires_at": now + timedelta(hours=settings.metasearch_cache_ttl_hours),
                    "updated_at": now,
                }
            },
            upsert=True,
        )

    return MetasearchQueryResponse(
        query=payload.query,
        classified_domain=domain,
        classified_intent=intent,
        detected_language=lang,
        cached=False,
        providers_queried=providers_queried,
        provider_errors=provider_errors,
        official_and_institutional_results=official_bucket,
        general_and_unverified_results=general_bucket,
    )
