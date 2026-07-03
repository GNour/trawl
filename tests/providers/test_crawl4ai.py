import httpx
import pytest
import respx

from trawl.errors import ProviderError
from trawl.providers.crawl4ai import Crawl4AIAdapter


@respx.mock
def test_crawl4ai_scrape_crawl_mode_normalizes_document():
    respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "results": [
                    {
                        "markdown": {"raw_markdown": "# Post", "fit_markdown": None},
                        "url": "https://example.com/post",
                    }
                ],
            },
        )
    )
    document = Crawl4AIAdapter().scrape("https://example.com/post")
    assert document.provider == "crawl4ai"
    assert document.content == "# Post"
    assert document.content_format == "markdown"


@respx.mock
def test_crawl4ai_scrape_crawl_mode_prefers_fit_markdown_when_present():
    respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "results": [
                    {
                        "markdown": {"raw_markdown": "# Full page", "fit_markdown": "# Fit"},
                        "url": "https://example.com/post",
                    }
                ],
            },
        )
    )
    document = Crawl4AIAdapter().scrape("https://example.com/post")
    assert document.content == "# Fit"


@respx.mock
def test_crawl4ai_scrape_md_mode_normalizes_document():
    respx.post("http://localhost:11235/md").mock(
        return_value=httpx.Response(200, json={"markdown": "# Fit content"})
    )
    document = Crawl4AIAdapter(mode="md").scrape("https://example.com/post")
    assert document.content == "# Fit content"


@respx.mock
def test_crawl4ai_sends_bearer_token_when_api_key_set():
    route = respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200, json={"success": True, "results": [{"markdown": {"raw_markdown": "x"}}]}
        )
    )
    Crawl4AIAdapter(api_key="token123").scrape("https://example.com")
    assert route.calls.last.request.headers["Authorization"] == "Bearer token123"


@respx.mock
def test_crawl4ai_sends_no_auth_header_when_no_key():
    route = respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200, json={"success": True, "results": [{"markdown": {"raw_markdown": "x"}}]}
        )
    )
    Crawl4AIAdapter().scrape("https://example.com")
    assert "Authorization" not in route.calls.last.request.headers


@respx.mock
def test_crawl4ai_scrape_raises_provider_error_on_success_false():
    respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(200, json={"success": False, "results": []})
    )
    with pytest.raises(ProviderError) as err:
        Crawl4AIAdapter().scrape("https://example.com")
    assert err.value.provider == "crawl4ai"


@respx.mock
def test_crawl4ai_scrape_wraps_connection_error():
    respx.post("http://localhost:11235/crawl").mock(side_effect=httpx.ConnectError("refused"))
    with pytest.raises(ProviderError):
        Crawl4AIAdapter().scrape("https://example.com")


def test_crawl4ai_custom_base_url():
    adapter = Crawl4AIAdapter(base_url="https://my-vps.example.com")
    assert adapter.base_url == "https://my-vps.example.com"
