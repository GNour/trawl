from __future__ import annotations

from trawl.models import CrawlResult, Document, SearchResponse

SEARCH = "search"
SCRAPE = "scrape"
CRAWL = "crawl"


class BaseAdapter:
    name: str
    capabilities: set[str]

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key
        if base_url:
            self.base_url = base_url

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities

    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        raise NotImplementedError(f"{self.name} does not support search")

    def scrape(self, url: str) -> Document:
        raise NotImplementedError(f"{self.name} does not support scrape")

    def crawl(self, url: str, max_pages: int = 10) -> CrawlResult:
        raise NotImplementedError(f"{self.name} does not support crawl")
