from trawl.models import CrawlResult, Document, RunMetadata, SearchResponse, SearchResult


def test_search_response_defaults():
    response = SearchResponse(
        provider="exa",
        results=[SearchResult(title="T", url="https://example.com", snippet="S", provider="exa")],
        metadata=RunMetadata(provider="exa", capability="search", latency_ms=12),
    )

    assert response.results[0].raw == {}
    assert response.metadata.fallbacks_attempted == []


def test_document_defaults():
    doc = Document(
        provider="firecrawl",
        url="https://example.com",
        title="Example",
        content="Body",
        content_format="markdown",
        metadata=RunMetadata(provider="firecrawl", capability="scrape", latency_ms=34),
    )

    assert doc.raw == {}
    assert doc.metadata.provider == "firecrawl"


def test_crawl_result_holds_many_documents():
    metadata = RunMetadata(provider="crawl4ai", capability="crawl", latency_ms=10)
    doc = Document(
        provider="crawl4ai",
        url="https://example.com/page-1",
        content="# Page 1",
        metadata=RunMetadata(provider="crawl4ai", capability="crawl", latency_ms=5),
    )
    result = CrawlResult(
        provider="crawl4ai",
        seed_url="https://example.com",
        documents=[doc],
        metadata=metadata,
    )
    assert result.documents[0].url == "https://example.com/page-1"
    assert result.metadata.capability == "crawl"