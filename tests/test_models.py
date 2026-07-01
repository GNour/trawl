from trawl.models import Document, RunMetadata, SearchResponse, SearchResult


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