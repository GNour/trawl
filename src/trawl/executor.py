from __future__ import annotations

from trawl.errors import AllProvidersFailed, ProviderError


class Executor:
    def __init__(self, adapters: dict[str, object]):
        self.adapters = adapters

    def search(self, plan: list[str], query: str, max_results: int = 5):
        attempts: list[str] = []
        for provider_name in plan:
            attempts.append(provider_name)
            try:
                response = self.adapters[provider_name].search(query, max_results=max_results)
                response.metadata.attempts = attempts
                response.metadata.fallbacks_attempted = attempts[:-1]
                return response
            except ProviderError:
                continue
        raise AllProvidersFailed("search", attempts)

    def scrape(self, plan: list[str], url: str):
        attempts: list[str] = []
        for provider_name in plan:
            attempts.append(provider_name)
            try:
                document = self.adapters[provider_name].scrape(url)
                document.metadata.attempts = attempts
                document.metadata.fallbacks_attempted = attempts[:-1]
                return document
            except ProviderError:
                continue
        raise AllProvidersFailed("scrape", attempts)
