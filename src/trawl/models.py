from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

Capability = Literal["search", "scrape", "crawl"]


class RunMetadata(BaseModel):
    provider: str
    capability: Capability
    latency_ms: int
    attempts: list[str] = Field(default_factory=list)
    fallbacks_attempted: list[str] = Field(default_factory=list)
    error: str | None = None


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str = ""
    provider: str
    raw: dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    provider: str
    results: list[SearchResult]
    metadata: RunMetadata


class Document(BaseModel):
    provider: str
    url: str
    title: str | None = None
    content: str
    content_format: Literal["markdown", "text", "html"] = "markdown"
    metadata: RunMetadata
    raw: dict[str, Any] = Field(default_factory=dict)


class CrawlResult(BaseModel):
    provider: str
    seed_url: str
    documents: list[Document]
    metadata: RunMetadata