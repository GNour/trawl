from trawl.config import ProviderConfig, RoutingConfig, TrawlConfig
from trawl.engine import Engine
from trawl.models import RunMetadata, SearchResponse
from trawl.providers.base import SEARCH


class FakeAdapter:
    name = "fake"
    capabilities = {SEARCH}

    def __init__(self, api_key):
        self.api_key = api_key

    def search(self, query, max_results=5):
        return SearchResponse(
            provider="fake",
            results=[],
            metadata=RunMetadata(provider="fake", capability="search", latency_ms=1),
        )


def test_engine_builds_from_config(monkeypatch):
    monkeypatch.setenv("FAKE_KEY", "key")
    config = TrawlConfig(
        providers={"fake": ProviderConfig(enabled=True, api_key_env="FAKE_KEY")},
        routing=RoutingConfig(search=["fake"]),
    )

    engine = Engine.from_config(config, registry={"fake": FakeAdapter})

    assert engine.search("q").provider == "fake"
