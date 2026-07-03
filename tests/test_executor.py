import pytest

from trawl.errors import AllProvidersFailed, ProviderError
from trawl.executor import Executor
from trawl.models import CrawlResult, Document, RunMetadata, SearchResponse


class FailingAdapter:
    name = "bad"

    def search(self, query, max_results=5):
        raise ProviderError("bad", "search", "boom")


class GoodAdapter:
    name = "good"

    def search(self, query, max_results=5):
        return SearchResponse(
            provider="good",
            results=[],
            metadata=RunMetadata(provider="good", capability="search", latency_ms=1),
        )


def test_executor_falls_back_after_provider_error():
    out = Executor({"bad": FailingAdapter(), "good": GoodAdapter()}).search(["bad", "good"], "q")

    assert out.provider == "good"
    assert out.metadata.fallbacks_attempted == ["bad"]


def test_executor_raises_aggregate_error_when_all_fail():
    with pytest.raises(AllProvidersFailed) as err:
        Executor({"bad": FailingAdapter()}).search(["bad"], "q")

    assert err.value.attempts == ["bad"]


class _StubCrawlAdapter:
    capabilities = {"crawl"}

    def crawl(self, url: str, max_pages: int = 10) -> CrawlResult:
        doc = Document(
            provider="stub",
            url=url,
            content="body",
            metadata=RunMetadata(provider="stub", capability="crawl", latency_ms=1),
        )
        return CrawlResult(
            provider="stub",
            seed_url=url,
            documents=[doc],
            metadata=RunMetadata(provider="stub", capability="crawl", latency_ms=1),
        )


def test_executor_crawl_returns_result_with_attempts():
    executor = Executor({"stub": _StubCrawlAdapter()})
    result = executor.crawl(["stub"], "https://example.com", max_pages=5)
    assert result.metadata.attempts == ["stub"]


def test_executor_crawl_raises_when_all_providers_fail():
    class _FailingAdapter:
        capabilities = {"crawl"}

        def crawl(self, url: str, max_pages: int = 10):
            raise ProviderError("stub", "crawl", "boom")

    executor = Executor({"stub": _FailingAdapter()})
    with pytest.raises(AllProvidersFailed):
        executor.crawl(["stub"], "https://example.com", max_pages=5)
