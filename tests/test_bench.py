from trawl.bench import (
    BenchmarkResult,
    ProviderRun,
    Workload,
    WorkloadItem,
    recommend_routes,
    render_markdown,
    run_benchmark,
)
from trawl.errors import ProviderError
from trawl.models import Document, RunMetadata, SearchResponse, SearchResult


def test_workload_loads_items(tmp_path):
    path = tmp_path / "workload.json"
    path.write_text(
        '{"items":[{"id":"s1","capability":"search","input":"agent docs"}]}',
        encoding="utf-8",
    )

    workload = Workload.load(path)

    assert workload.items == [WorkloadItem(id="s1", capability="search", input="agent docs")]


class SearchAdapter:
    name = "searcher"
    capabilities = {"search"}

    def search(self, query, max_results=5):
        return SearchResponse(
            provider="searcher",
            results=[
                SearchResult(
                    title="Docs",
                    url="https://docs.example.com",
                    snippet="agent docs",
                    provider="searcher",
                )
            ],
            metadata=RunMetadata(provider="searcher", capability="search", latency_ms=12),
        )


class ScrapeAdapter:
    name = "scraper"
    capabilities = {"scrape"}

    def scrape(self, url):
        return Document(
            provider="scraper",
            url=url,
            title="Post",
            content="hello benchmark",
            content_format="markdown",
            metadata=RunMetadata(provider="scraper", capability="scrape", latency_ms=20),
        )


class FailingAdapter:
    name = "bad"
    capabilities = {"search"}

    def search(self, query, max_results=5):
        raise ProviderError("bad", "search", "boom")


def test_run_benchmark_records_success_and_failures():
    workload = Workload(
        items=[
            WorkloadItem(
                id="s1",
                capability="search",
                input="agent docs",
                expected_domains=["docs.example.com"],
            ),
        ]
    )

    result = run_benchmark(workload, {"searcher": SearchAdapter(), "bad": FailingAdapter()})

    assert len(result.runs) == 2
    assert result.runs[0].success is True
    assert result.runs[0].expected_domain_hit is True
    assert result.runs[1].success is False


class _CrawlCapableAdapter:
    capabilities = {"crawl"}

    def crawl(self, url: str, max_pages: int = 10):
        raise AssertionError("bench must not call crawl() yet — capability is unsupported")

    def scrape(self, url: str):
        raise AssertionError("bench must not fall through to scrape() for a crawl item")


def test_crawl_workload_item_fails_explicitly_not_silently():
    workload = Workload(items=[WorkloadItem(id="c1", capability="crawl", input="https://example.com")])
    result = run_benchmark(workload, {"stub": _CrawlCapableAdapter()})
    run = result.runs[0]
    assert run.success is False
    assert "not yet supported" in (run.error or "")


def test_recommend_routes_prefers_more_successes_then_lower_latency():
    result = BenchmarkResult(
        runs=[
            ProviderRun(
                item_id="1", provider="a", capability="search", success=True, latency_ms=50
            ),
            ProviderRun(item_id="2", provider="a", capability="search", success=False),
            ProviderRun(
                item_id="1", provider="b", capability="search", success=True, latency_ms=20
            ),
            ProviderRun(
                item_id="2", provider="b", capability="search", success=True, latency_ms=30
            ),
        ]
    )

    assert recommend_routes(result)["search"] == ["b", "a"]


def test_render_markdown_includes_route_snippet():
    result = BenchmarkResult(
        runs=[
            ProviderRun(
                item_id="1", provider="exa", capability="search", success=True, latency_ms=20
            )
        ]
    )

    markdown = render_markdown(result)

    assert "# trawl Benchmark Report" in markdown
    assert 'search = ["exa"]' in markdown
