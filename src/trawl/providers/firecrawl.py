from __future__ import annotations

import time

import httpx

from trawl.errors import ProviderError
from trawl.models import Document, RunMetadata, SearchResponse, SearchResult
from trawl.providers.base import SCRAPE, SEARCH, BaseAdapter


class FirecrawlAdapter(BaseAdapter):
    name = "firecrawl"
    capabilities = {SEARCH, SCRAPE}
    base_url = "https://api.firecrawl.dev/v1"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        started = time.perf_counter()
        response = httpx.post(
            f"{self.base_url}/search",
            headers=self._headers(),
            json={"query": query, "limit": max_results},
            timeout=30,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            raise ProviderError("firecrawl", "search", response.text, response.status_code)

        data = response.json().get("data", [])
        results = [
            SearchResult(
                title=item.get("title") or item.get("url", ""),
                url=item.get("url", ""),
                snippet=item.get("description") or item.get("snippet") or "",
                provider="firecrawl",
                raw=item,
            )
            for item in data
            if item.get("url")
        ]
        return SearchResponse(
            provider="firecrawl",
            results=results,
            metadata=RunMetadata(provider="firecrawl", capability="search", latency_ms=latency_ms),
        )

    def scrape(self, url: str) -> Document:
        started = time.perf_counter()
        response = httpx.post(
            f"{self.base_url}/scrape",
            headers=self._headers(),
            json={"url": url, "formats": ["markdown"]},
            timeout=60,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            raise ProviderError("firecrawl", "scrape", response.text, response.status_code)

        data = response.json().get("data", {})
        metadata = data.get("metadata", {})
        return Document(
            provider="firecrawl",
            url=url,
            title=metadata.get("title"),
            content=data.get("markdown") or data.get("content") or "",
            content_format="markdown",
            metadata=RunMetadata(provider="firecrawl", capability="scrape", latency_ms=latency_ms),
            raw=data,
        )
