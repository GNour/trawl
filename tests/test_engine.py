from trawl.config import ProviderConfig, RoutingConfig, TrawlConfig
from trawl.engine import Engine
from trawl.models import RunMetadata, SearchResponse
from trawl.providers.base import SEARCH


class FakeAdapter:
    name = "fake"
    capabilities = {SEARCH}

    def __init__(self, api_key=None, base_url=None, mode=None):
        self.api_key = api_key
        self.base_url = base_url
        self.mode = mode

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


def test_engine_skips_provider_with_missing_key(monkeypatch):
    monkeypatch.delenv("MISSING_KEY", raising=False)
    monkeypatch.setenv("FAKE_KEY", "key")
    config = TrawlConfig(
        providers={
            "fake": ProviderConfig(enabled=True, api_key_env="FAKE_KEY"),
            "unconfigured": ProviderConfig(enabled=True, api_key_env="MISSING_KEY"),
        },
        routing=RoutingConfig(search=["unconfigured", "fake"]),
    )

    engine = Engine.from_config(config, registry={"fake": FakeAdapter, "unconfigured": FakeAdapter})

    assert "unconfigured" not in engine.adapters
    assert "fake" in engine.adapters
    assert "unconfigured" in engine.skipped
    assert "MISSING_KEY" in engine.skipped["unconfigured"]
    assert engine.search("q").provider == "fake"


def test_engine_passes_crawl4ai_mode_to_adapter():
    config = TrawlConfig(
        providers={
            "crawl4ai": ProviderConfig(enabled=True, base_url="http://localhost:11235", mode="md")
        }
    )

    engine = Engine.from_config(config, registry={"crawl4ai": FakeAdapter})

    assert engine.adapters["crawl4ai"].mode == "md"
