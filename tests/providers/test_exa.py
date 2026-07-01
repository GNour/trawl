import httpx
import pytest
import respx

from trawl.errors import ProviderError
from trawl.providers.exa import ExaAdapter


@respx.mock
def test_exa_search_normalizes_results():
    respx.post("https://api.exa.ai/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {"title": "Doc", "url": "https://docs.example.com", "text": "Docs body"},
                ]
            },
        )
    )

    response = ExaAdapter("key").search("structured output docs", max_results=3)

    assert response.provider == "exa"
    assert response.results[0].url == "https://docs.example.com"
    assert response.results[0].snippet == "Docs body"


@respx.mock
def test_exa_scrape_normalizes_document():
    respx.post("https://api.exa.ai/contents").mock(
        return_value=httpx.Response(
            200,
            json={"results": [{"url": "https://example.com", "title": "Example", "text": "Body"}]},
        )
    )

    document = ExaAdapter("key").scrape("https://example.com")

    assert document.provider == "exa"
    assert document.title == "Example"
    assert document.content == "Body"


@respx.mock
def test_exa_http_error_raises_provider_error():
    respx.post("https://api.exa.ai/search").mock(return_value=httpx.Response(401, text="bad key"))

    with pytest.raises(ProviderError) as err:
        ExaAdapter("key").search("q")

    assert err.value.provider == "exa"
    assert err.value.status_code == 401
