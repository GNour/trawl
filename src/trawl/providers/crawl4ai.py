from __future__ import annotations

import time

import httpx

from trawl.errors import ProviderError
from trawl.models import Document, RunMetadata
from trawl.providers.base import CRAWL, SCRAPE, BaseAdapter


class Crawl4AIAdapter(BaseAdapter):
    name = "crawl4ai"
    capabilities = {SCRAPE, CRAWL}
    base_url = "http://localhost:11235"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        mode: str = "crawl",
    ):
        super().__init__(api_key=api_key, base_url=base_url)
        self.mode = mode

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _post(self, path: str, json: dict) -> dict:
        try:
            response = httpx.post(
                f"{self.base_url}{path}", headers=self._headers(), json=json, timeout=60
            )
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise ProviderError("crawl4ai", "scrape", f"could not reach {self.base_url}: {exc}")
        if response.status_code >= 400:
            raise ProviderError("crawl4ai", "scrape", response.text, response.status_code)
        return response.json()

    def _extract_markdown(self, item: dict) -> str:
        markdown = item.get("markdown")
        if isinstance(markdown, dict):
            return markdown.get("fit_markdown") or markdown.get("raw_markdown") or ""
        return markdown or ""

    def scrape(self, url: str) -> Document:
        started = time.perf_counter()
        if self.mode == "md":
            data = self._post("/md", {"url": url, "f": "fit"})
            content = data.get("markdown") or ""
            raw = data
        else:
            data = self._post("/crawl", {"urls": [url]})
            if not data.get("success"):
                raise ProviderError("crawl4ai", "scrape", "crawl4ai reported success=false")
            result = (data.get("results") or [{}])[0]
            content = self._extract_markdown(result)
            raw = result
        latency_ms = int((time.perf_counter() - started) * 1000)
        return Document(
            provider="crawl4ai",
            url=url,
            content=content,
            content_format="markdown",
            metadata=RunMetadata(provider="crawl4ai", capability="scrape", latency_ms=latency_ms),
            raw=raw,
        )
