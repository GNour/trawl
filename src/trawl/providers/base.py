from __future__ import annotations

from abc import ABC, abstractmethod

from trawl.models import Document, SearchResponse

SEARCH = "search"
SCRAPE = "scrape"


class BaseAdapter(ABC):
    name: str
    capabilities: set[str]

    def __init__(self, api_key: str):
        self.api_key = api_key

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities

    @abstractmethod
    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        raise NotImplementedError

    @abstractmethod
    def scrape(self, url: str) -> Document:
        raise NotImplementedError
