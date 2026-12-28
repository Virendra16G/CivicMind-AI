"""Pluggable async metasearch providers (SearXNG primary + optional Brave/Tavily)."""

from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import Settings


@dataclass
class RawSearchResult:
    title: str
    url: str
    snippet: str
    provider: str
    published_date: str | None = None
    rank: int = 10


class SearchProvider(Protocol):
    name: str

    async def search(
        self, query: str, *, language: str = "en", max_results: int = 10
    ) -> list[RawSearchResult]: ...


class SearXNGProvider:
    """Self-hosted open-source SearXNG JSON API provider (zero per-query cost)."""

    name = "searxng"

    def __init__(self, base_url: str, timeout: float = 4.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def search(
        self, query: str, *, language: str = "en", max_results: int = 10
    ) -> list[RawSearchResult]:
        params = {
            "q": query,
            "format": "json",
            "language": "mr" if language == "mr" else "en-IN",
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(f"{self.base_url}/search", params=params)
            resp.raise_for_status()
            data = resp.json()

        results: list[RawSearchResult] = []
        for idx, item in enumerate(data.get("results", [])[:max_results], start=1):
            url = item.get("url") or ""
            title = item.get("title") or ""
            if not url or not title:
                continue
            results.append(
                RawSearchResult(
                    title=title,
                    url=url,
                    snippet=item.get("content") or "",
                    provider=self.name,
                    published_date=item.get("publishedDate"),
                    rank=idx,
                )
            )
        return results


class BraveSearchProvider:
    """Optional Brave Search API free-tier provider (2,000 queries/month)."""

    name = "brave"

    def __init__(self, api_key: str, timeout: float = 4.0) -> None:
        self.api_key = api_key
        self.timeout = timeout

    async def search(
        self, query: str, *, language: str = "en", max_results: int = 10
    ) -> list[RawSearchResult]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                headers={"X-Subscription-Token": self.api_key, "Accept": "application/json"},
                params={"q": query, "count": min(max_results, 20), "country": "IN"},
            )
            resp.raise_for_status()
            data = resp.json()

        results: list[RawSearchResult] = []
        web_items = (data.get("web") or {}).get("results", [])
        for idx, item in enumerate(web_items[:max_results], start=1):
            if not item.get("url") or not item.get("title"):
                continue
            results.append(
                RawSearchResult(
                    title=item["title"],
                    url=item["url"],
                    snippet=item.get("description") or "",
                    provider=self.name,
                    published_date=item.get("age"),
                    rank=idx,
                )
            )
        return results


class TavilySearchProvider:
    """Optional Tavily Search API free-tier provider (1,000 queries/month)."""

    name = "tavily"

    def __init__(self, api_key: str, timeout: float = 4.0) -> None:
        self.api_key = api_key
        self.timeout = timeout

    async def search(
        self, query: str, *, language: str = "en", max_results: int = 10
    ) -> list[RawSearchResult]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": self.api_key,
                    "query": query,
                    "max_results": min(max_results, 10),
                },
            )
            resp.raise_for_status()
            data = resp.json()

        results: list[RawSearchResult] = []
        for idx, item in enumerate(data.get("results", [])[:max_results], start=1):
            if not item.get("url") or not item.get("title"):
                continue
            results.append(
                RawSearchResult(
                    title=item["title"],
                    url=item["url"],
                    snippet=item.get("content") or "",
                    provider=self.name,
                    published_date=item.get("published_date"),
                    rank=idx,
                )
            )
        return results


def build_active_providers(settings: Settings) -> list[SearchProvider]:
    """Instantiate configured search providers (SearXNG always primary)."""
    providers: list[SearchProvider] = [
        SearXNGProvider(
            base_url=settings.searxng_base_url,
            timeout=settings.metasearch_timeout_seconds,
        )
    ]
    if settings.brave_search_api_key:
        providers.append(
            BraveSearchProvider(
                api_key=settings.brave_search_api_key,
                timeout=settings.metasearch_timeout_seconds,
            )
        )
    if settings.tavily_api_key:
        providers.append(
            TavilySearchProvider(
                api_key=settings.tavily_api_key,
                timeout=settings.metasearch_timeout_seconds,
            )
        )
    return providers
