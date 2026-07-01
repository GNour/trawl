import httpx
import pytest
import respx

from trawl.errors import ProviderError
from trawl.providers.firecrawl import FirecrawlAdapter


@respx.mock
def test_firecrawl_search_normalizes_results():
    respx.post("https://api.firecrawl.dev/v1/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [
                    {"title": "A", "url": "https://a.com", "description": "Alpha"},
                    {"title": "B", "url": "https://b.com", "description": "Beta"},
                ]
            },
        )
    )

    response = FirecrawlAdapter("key").search("agent search", max_results=2)

    assert response.provider == "firecrawl"
    assert response.results[0].title == "A"
    assert response.results[0].snippet == "Alpha"
    assert response.metadata.provider == "firecrawl"


@respx.mock
def test_firecrawl_scrape_normalizes_document():
    respx.post("https://api.firecrawl.dev/v1/scrape").mock(
        return_value=httpx.Response(
            200,
            json={"data": {"metadata": {"title": "Post"}, "markdown": "# Post"}},
        )
    )

    document = FirecrawlAdapter("key").scrape("https://example.com/post")

    assert document.provider == "firecrawl"
    assert document.title == "Post"
    assert document.content == "# Post"
    assert document.content_format == "markdown"


@respx.mock
def test_firecrawl_http_error_raises_provider_error():
    respx.post("https://api.firecrawl.dev/v1/search").mock(
        return_value=httpx.Response(401, text="bad key")
    )

    with pytest.raises(ProviderError) as err:
        FirecrawlAdapter("key").search("q")

    assert err.value.provider == "firecrawl"
    assert err.value.status_code == 401
