from __future__ import annotations

import time

import httpx

from trawl.errors import ProviderError
from trawl.models import Document, RunMetadata, SearchResponse, SearchResult
from trawl.providers.base import SCRAPE, SEARCH, BaseAdapter


class ExaAdapter(BaseAdapter):
    name = "exa"
    capabilities = {SEARCH, SCRAPE}
    base_url = "https://api.exa.ai"

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self.api_key, "Content-Type": "application/json"}

    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        started = time.perf_counter()
        response = httpx.post(
            f"{self.base_url}/search",
            headers=self._headers(),
            json={"query": query, "numResults": max_results},
            timeout=30,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            raise ProviderError("exa", "search", response.text, response.status_code)

        results = [
            SearchResult(
                title=item.get("title") or item.get("url", ""),
                url=item.get("url", ""),
                snippet=item.get("text") or item.get("summary") or "",
                provider="exa",
                raw=item,
            )
            for item in response.json().get("results", [])
            if item.get("url")
        ]
        return SearchResponse(
            provider="exa",
            results=results,
            metadata=RunMetadata(provider="exa", capability="search", latency_ms=latency_ms),
        )

    def scrape(self, url: str) -> Document:
        started = time.perf_counter()
        response = httpx.post(
            f"{self.base_url}/contents",
            headers=self._headers(),
            json={"urls": [url], "text": True},
            timeout=60,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            raise ProviderError("exa", "scrape", response.text, response.status_code)

        data = (response.json().get("results") or [{}])[0]
        return Document(
            provider="exa",
            url=data.get("url") or url,
            title=data.get("title"),
            content=data.get("text") or "",
            content_format="text",
            metadata=RunMetadata(provider="exa", capability="scrape", latency_ms=latency_ms),
            raw=data,
        )
