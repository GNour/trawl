from __future__ import annotations

from trawl.config import TrawlConfig, resolve_api_key
from trawl.errors import ConfigError
from trawl.executor import Executor
from trawl.providers import ADAPTER_REGISTRY
from trawl.routing import PriorityRouter


class Engine:
    def __init__(
        self,
        config: TrawlConfig,
        adapters: dict[str, object],
        skipped: dict[str, str] | None = None,
    ):
        self.config = config
        self.adapters = adapters
        self.skipped = skipped or {}

    @classmethod
    def from_config(cls, config: TrawlConfig, registry=None):
        registry = registry or ADAPTER_REGISTRY
        adapters = {}
        skipped = {}
        for name, provider in config.providers.items():
            if not provider.enabled or name not in registry:
                continue
            try:
                adapter_kwargs = {
                    "api_key": resolve_api_key(name, provider),
                    "base_url": provider.base_url,
                }
                if name == "crawl4ai":
                    adapter_kwargs["mode"] = provider.mode
                adapters[name] = registry[name](**adapter_kwargs)
            except ConfigError as exc:
                skipped[name] = str(exc)
        return cls(config, adapters, skipped)

    def provider_capabilities(self) -> dict[str, set[str]]:
        return {name: adapter.capabilities for name, adapter in self.adapters.items()}

    def search(self, query: str, max_results: int = 5, provider: str | None = None):
        router = PriorityRouter(self.config.routing.search)
        plan = router.plan(
            "search", list(self.adapters), self.provider_capabilities(), forced=provider
        )
        return Executor(self.adapters).search(plan, query, max_results=max_results)

    def scrape(self, url: str, provider: str | None = None):
        router = PriorityRouter(self.config.routing.scrape)
        plan = router.plan(
            "scrape", list(self.adapters), self.provider_capabilities(), forced=provider
        )
        return Executor(self.adapters).scrape(plan, url)

    def crawl(self, url: str, max_pages: int = 10, provider: str | None = None):
        router = PriorityRouter(self.config.routing.crawl)
        plan = router.plan(
            "crawl", list(self.adapters), self.provider_capabilities(), forced=provider
        )
        return Executor(self.adapters).crawl(plan, url, max_pages=max_pages)
