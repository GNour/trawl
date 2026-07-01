import pytest

from trawl.errors import AllProvidersFailed, ProviderError
from trawl.executor import Executor
from trawl.models import RunMetadata, SearchResponse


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
