"""URL canonicalization, SSRF/redirect validation, spam defense & 4-tier trust classifier."""

import ipaddress
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import httpx
from pymongo.asynchronous.database import AsyncDatabase

from app.database.indexes import DOCUMENTS_COLLECTION, SOURCE_REGISTRY_COLLECTION
from app.schemas.metasearch import TrustTier

_TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "fbclid", "gclid", "mc_cid", "mc_eid", "ref",
}
_SPAM_PATTERNS = [
    re.compile(r"100%\s*free\s*(money|cash)", re.IGNORECASE),
    re.compile(r"(click\s+here\s+now|win\s+cash|guaranteed\s+loan)", re.IGNORECASE),
    re.compile(r"!!!+"),
]
_INSTITUTIONAL_SUFFIXES = (".edu.in", ".ac.in")

TRUST_LABELS: dict[TrustTier, str] = {
    "verified_official_source": "Verified Official Source",
    "recognized_institutional_source": "Recognized Institutional Source (Not Yet Reviewed)",
    "general_information_source": "General Information Source (Unverified)",
    "unverified_source": "Unverified / Flagged Source",
}


def canonicalize_url(raw_url: str) -> tuple[str | None, str]:
    """Normalize URL and return (canonical_url, hostname). Returns (None, '') if invalid."""
    try:
        parsed = urlparse(raw_url.strip())
    except ValueError:
        return None, ""

    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        return None, ""

    hostname = parsed.hostname.strip().lower()
    if is_private_or_unsafe_host(hostname):
        return None, ""

    # Normalize to https for deduplication comparison, strip tracking params & fragment
    clean_query = urlencode(
        sorted(
            (k, v)
            for k, v in parse_qsl(parsed.query, keep_blank_values=False)
            if k.lower() not in _TRACKING_PARAMS
        )
    )
    path = parsed.path.rstrip("/") or "/"
    canonical = urlunparse(("https", hostname, path, "", clean_query, ""))
    return canonical, hostname


def is_private_or_unsafe_host(hostname: str) -> bool:
    """Block localhost, private networks, link-local metadata IPs, and invalid hosts (SSRF)."""
    if not hostname or hostname in {"localhost", "localhost.localdomain"}:
        return True
    if hostname.endswith((".local", ".internal", ".localhost")):
        return True
    try:
        ip = ipaddress.ip_address(hostname)
        return (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
        )
    except ValueError:
        return "." not in hostname


def is_manipulated_or_spam(title: str, snippet: str) -> bool:
    combined = f"{title} {snippet}"
    return any(p.search(combined) for p in _SPAM_PATTERNS)


async def validate_redirects(
    url: str,
    *,
    max_hops: int = 3,
    timeout: float = 2.0,
) -> tuple[str, str | None]:
    """Follow up to max_hops safe redirects and return (final_url, warning_or_none)."""
    canonical, initial_host = canonicalize_url(url)
    if not canonical:
        return url, "Invalid or unsafe URL rejected."

    current = url
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
            for _ in range(max_hops):
                resp = await client.head(current)
                if resp.status_code in {301, 302, 303, 307, 308} and resp.headers.get("location"):
                    next_url = str(resp.url.join(resp.headers["location"]))
                    next_canon, next_host = canonicalize_url(next_url)
                    if not next_canon or not next_host:
                        return current, "Redirect points to an unsafe or invalid URL."
                    current = next_url
                else:
                    break
    except httpx.HTTPError:
        return url, None

    _, final_host = canonicalize_url(current)
    if final_host and final_host != initial_host:
        return current, f"Redirected across hosts ({initial_host} -> {final_host})."
    return current, None


async def classify_source_trust(
    db: AsyncDatabase,
    *,
    canonical_url: str,
    hostname: str,
    title: str,
    snippet: str,
    redirect_warning: str | None = None,
) -> tuple[TrustTier, str, object | None]:
    """Classify a search result into one of 4 explicit trust tiers.

    CRITICAL RULE: A `.gov.in` suffix alone NEVER grants `verified_official_source`.
    Only URLs matching a human-verified document AND an active allowlisted hostname
    receive `verified_official_source`.
    """
    if not canonical_url or not hostname or is_manipulated_or_spam(title, snippet):
        return "unverified_source", TRUST_LABELS["unverified_source"], None

    if redirect_warning and "unsafe" in redirect_warning.lower():
        return "unverified_source", TRUST_LABELS["unverified_source"], None

    allowlisted = await db[SOURCE_REGISTRY_COLLECTION].find_one(
        {"hostname": hostname, "is_active": True}
    )

    # Check if this exact URL has been human-verified in CivicMind AI's `documents`
    if allowlisted is not None:
        verified_doc = await db[DOCUMENTS_COLLECTION].find_one(
            {
                "verification_status": "verified",
                "source_url": {"$in": [canonical_url, canonical_url.rstrip("/")]},
            }
        )
        if verified_doc is not None and not redirect_warning:
            return (
                "verified_official_source",
                TRUST_LABELS["verified_official_source"],
                verified_doc.get("last_verified_at"),
            )
        if not redirect_warning:
            return (
                "recognized_institutional_source",
                TRUST_LABELS["recognized_institutional_source"],
                None,
            )
        # Allowlisted host redirected to a different host -> downgrade!
        return "unverified_source", TRUST_LABELS["unverified_source"], None

    if hostname.endswith(_INSTITUTIONAL_SUFFIXES) and not redirect_warning:
        return (
            "recognized_institutional_source",
            TRUST_LABELS["recognized_institutional_source"],
            None,
        )

    if redirect_warning:
        return "unverified_source", TRUST_LABELS["unverified_source"], None

    return "general_information_source", TRUST_LABELS["general_information_source"], None
