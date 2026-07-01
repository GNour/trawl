from __future__ import annotations

from trawl.config import TrawlConfig, resolve_api_key
from trawl.executor import Executor
from trawl.providers import ADAPTER_REGISTRY
from trawl.routing import PriorityRouter


class Engine:
    def __init__(self, config: TrawlConfig, adapters: dict[str, object]):
        self.config = config
        self.adapters = adapters

    @classmethod
    def from_config(cls, config: TrawlConfig, registry=None):
        registry = registry or ADAPTER_REGISTRY
        adapters = {}
        for name, provider in config.providers.items():
            if provider.enabled and name in registry:
                adapters[name] = registry[name](resolve_api_key(name, provider))
        return cls(config, adapters)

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
