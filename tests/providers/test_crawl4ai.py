import json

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


def test_extract_markdown_returns_empty_string_when_markdown_key_absent():
    adapter = Crawl4AIAdapter()
    assert adapter._extract_markdown({"url": "https://example.com/post"}) == ""


@respx.mock
def test_crawl4ai_crawl_returns_multiple_documents():
    respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "results": [
                    {"markdown": {"raw_markdown": "# Home"}, "url": "https://example.com"},
                    {"markdown": {"raw_markdown": "# About"}, "url": "https://example.com/about"},
                ],
            },
        )
    )
    result = Crawl4AIAdapter().crawl("https://example.com", max_pages=10)
    assert result.seed_url == "https://example.com"
    assert len(result.documents) == 2
    assert result.documents[1].url == "https://example.com/about"
    assert result.documents[1].content == "# About"


@respx.mock
def test_crawl4ai_crawl_sends_bfs_deep_crawl_strategy_with_max_pages():
    route = respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(200, json={"success": True, "results": []})
    )
    Crawl4AIAdapter().crawl("https://example.com", max_pages=3)
    sent = route.calls.last.request
    payload = json.loads(sent.content)
    crawler_config = payload["crawler_config"]
    assert crawler_config["type"] == "CrawlerRunConfig"
    strategy = crawler_config["params"]["deep_crawl_strategy"]
    assert strategy["type"] == "BFSDeepCrawlStrategy"
    assert strategy["params"]["max_pages"] == 3
    assert strategy["params"]["max_depth"] == 3


@respx.mock
def test_crawl4ai_crawl_wraps_connection_error():
    respx.post("http://localhost:11235/crawl").mock(side_effect=httpx.ConnectError("refused"))
    with pytest.raises(ProviderError):
        Crawl4AIAdapter().crawl("https://example.com")


@respx.mock
def test_crawl4ai_crawl_uses_crawl_capability_for_http_error():
    respx.post("http://localhost:11235/crawl").mock(return_value=httpx.Response(503, text="busy"))

    with pytest.raises(ProviderError) as err:
        Crawl4AIAdapter().crawl("https://example.com")

    assert err.value.capability == "crawl"
    assert err.value.status_code == 503


@respx.mock
def test_crawl4ai_crawl_uses_crawl_capability_for_success_false():
    respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(200, json={"success": False, "results": []})
    )

    with pytest.raises(ProviderError) as err:
        Crawl4AIAdapter().crawl("https://example.com")

    assert err.value.capability == "crawl"


@respx.mock
def test_crawl4ai_crawl_returns_document_with_empty_content_when_markdown_key_absent():
    respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "results": [{"url": "https://example.com"}],
            },
        )
    )
    result = Crawl4AIAdapter().crawl("https://example.com", max_pages=1)
    assert result.documents[0].content == ""
