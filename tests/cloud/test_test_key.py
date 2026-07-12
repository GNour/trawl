import pytest

from trawl.errors import ProviderError
from trawl.models import RunMetadata, SearchResponse
from trawl.providers.base import SEARCH, BaseAdapter


class GoodAdapter(BaseAdapter):
    name = "good"
    capabilities = {SEARCH}

    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        return SearchResponse(
            provider=self.name,
            results=[],
            metadata=RunMetadata(provider=self.name, capability="search", latency_ms=1),
        )


class BadAdapter(GoodAdapter):
    name = "bad"

    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        raise ProviderError(self.name, "search", "invalid key", status_code=401)


@pytest.fixture
def patch_registry(monkeypatch):
    import trawl_cloud.routers.providers as providers

    monkeypatch.setitem(providers.ADAPTER_REGISTRY, "good", GoodAdapter)
    monkeypatch.setitem(providers.ADAPTER_REGISTRY, "bad", BadAdapter)


def test_test_key_ok(client, auth_headers, patch_registry):
    client.put("/v1/providers/good", headers=auth_headers, json={"api_key": "key"})

    response = client.post("/v1/providers/good/test", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {"provider": "good", "ok": True, "detail": "ok"}


def test_test_key_failure_reports_safe_reason(client, auth_headers, patch_registry):
    client.put("/v1/providers/bad", headers=auth_headers, json={"api_key": "key"})

    response = client.post("/v1/providers/bad/test", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert response.json()["detail"] == "invalid key"


def test_test_key_unknown_provider_returns_false(client, auth_headers):
    client.put("/v1/providers/nosuch", headers=auth_headers, json={"api_key": "key"})

    response = client.post("/v1/providers/nosuch/test", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["ok"] is False
