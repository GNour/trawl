---
title: "MVP 1 Slice 3 - Local Workload Benchmark Implementation Plan"
tags:
  - type/project
  - status/evergreen
  - topic/backend
  - topic/ai
  - topic/open-source
  - ai/ready
source: derived from docs/plans/0006-slice-6-eval-benchmark.md and MVP product spec
created: 2026-07-01
updated: 2026-07-01
---

# MVP 1 Slice 3 - Local Workload Benchmark Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `trawl bench`, a local deterministic workload benchmark that compares enabled
providers and writes JSON plus Markdown reports.

**Architecture:** The benchmark is local and open-source. It runs workload items through provider
adapters, records deterministic metrics, recommends static route orders, and renders a Markdown
report. It does not use an LLM judge, hosted benchmark pipeline, telemetry upload, or
`QualityStrategy`.

**Tech Stack:** Python 3.11+, existing `Engine` and adapters, `pydantic` models, `typer` CLI,
`pytest` with fake adapters.

**Derived From:** [[plans/0006-slice-6-eval-benchmark|Slice 6 - Eval Harness + Public Benchmark + QualityStrategy]],
trimmed to local workload benchmarking only.

---

## File Structure

```text
src/trawl/
  bench.py
  cli.py
tests/
  test_bench.py
  test_cli_bench.py
examples/
  workload.json
  benchmark-report.md
```

## Task 1: Benchmark Models And Workload Loader

**Files:**
- Create: `src/trawl/bench.py`
- Test: `tests/test_bench.py`

- [ ] **Step 1: Write workload loader tests**

`tests/test_bench.py`:
```python
from trawl.bench import Workload, WorkloadItem


def test_workload_loads_items(tmp_path):
    path = tmp_path / "workload.json"
    path.write_text(
        '{"items":[{"id":"s1","capability":"search","input":"agent docs"}]}',
        encoding="utf-8",
    )

    workload = Workload.load(path)

    assert workload.items == [WorkloadItem(id="s1", capability="search", input="agent docs")]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_bench.py -v`

Expected: FAIL because `trawl.bench` does not exist.

- [ ] **Step 3: Implement benchmark models and loader**

`src/trawl/bench.py`:
```python
from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, Field

from trawl.models import Capability


class WorkloadItem(BaseModel):
    id: str
    capability: Capability
    input: str
    expected_domains: list[str] = Field(default_factory=list)
    must_include: list[str] = Field(default_factory=list)
    notes: str | None = None


class Workload(BaseModel):
    items: list[WorkloadItem]

    @classmethod
    def load(cls, path: Path | str) -> "Workload":
        return cls.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


class ProviderRun(BaseModel):
    item_id: str
    provider: str
    capability: Capability
    success: bool
    latency_ms: int | None = None
    result_count: int = 0
    content_length: int = 0
    expected_domain_hit: bool = False
    must_include_hit: bool = False
    error: str | None = None


class BenchmarkResult(BaseModel):
    runs: list[ProviderRun]
```

- [ ] **Step 4: Run workload tests**

Run: `pytest tests/test_bench.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/trawl/bench.py tests/test_bench.py
git commit -m "feat(mvp): add benchmark workload models"
```

## Task 2: Benchmark Runner

**Files:**
- Modify: `src/trawl/bench.py`
- Test: `tests/test_bench.py`

- [ ] **Step 1: Add runner tests**

Append to `tests/test_bench.py`:
```python
from trawl.bench import run_benchmark
from trawl.errors import ProviderError
from trawl.models import Document, RunMetadata, SearchResponse, SearchResult


class SearchAdapter:
    name = "searcher"
    capabilities = {"search"}

    def search(self, query, max_results=5):
        return SearchResponse(
            provider="searcher",
            results=[SearchResult(title="Docs", url="https://docs.example.com", snippet="agent docs", provider="searcher")],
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
            WorkloadItem(id="s1", capability="search", input="agent docs", expected_domains=["docs.example.com"]),
        ]
    )

    result = run_benchmark(workload, {"searcher": SearchAdapter(), "bad": FailingAdapter()})

    assert len(result.runs) == 2
    assert result.runs[0].success is True
    assert result.runs[0].expected_domain_hit is True
    assert result.runs[1].success is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_bench.py -v`

Expected: FAIL because `run_benchmark` does not exist.

- [ ] **Step 3: Implement runner**

Append to `src/trawl/bench.py`:
```python
from trawl.errors import ProviderError


def _domain_hit(urls: list[str], domains: list[str]) -> bool:
    return any(domain in url for domain in domains for url in urls)


def _must_include_hit(text: str, phrases: list[str]) -> bool:
    lowered = text.lower()
    return all(phrase.lower() in lowered for phrase in phrases) if phrases else False


def run_benchmark(workload: Workload, adapters: dict[str, object]) -> BenchmarkResult:
    runs: list[ProviderRun] = []
    for item in workload.items:
        for provider, adapter in adapters.items():
            if item.capability not in adapter.capabilities:
                continue
            try:
                if item.capability == "search":
                    response = adapter.search(item.input)
                    urls = [result.url for result in response.results]
                    text = " ".join([result.title + " " + result.snippet for result in response.results])
                    runs.append(
                        ProviderRun(
                            item_id=item.id,
                            provider=provider,
                            capability="search",
                            success=True,
                            latency_ms=response.metadata.latency_ms,
                            result_count=len(response.results),
                            expected_domain_hit=_domain_hit(urls, item.expected_domains),
                            must_include_hit=_must_include_hit(text, item.must_include),
                        )
                    )
                else:
                    document = adapter.scrape(item.input)
                    runs.append(
                        ProviderRun(
                            item_id=item.id,
                            provider=provider,
                            capability="scrape",
                            success=True,
                            latency_ms=document.metadata.latency_ms,
                            content_length=len(document.content),
                            expected_domain_hit=_domain_hit([document.url], item.expected_domains),
                            must_include_hit=_must_include_hit(document.content, item.must_include),
                        )
                    )
            except ProviderError as exc:
                runs.append(
                    ProviderRun(
                        item_id=item.id,
                        provider=provider,
                        capability=item.capability,
                        success=False,
                        error=str(exc),
                    )
                )
    return BenchmarkResult(runs=runs)
```

- [ ] **Step 4: Run benchmark tests**

Run: `pytest tests/test_bench.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/trawl/bench.py tests/test_bench.py
git commit -m "feat(mvp): add local benchmark runner"
```

## Task 3: Markdown Report Renderer

**Files:**
- Modify: `src/trawl/bench.py`
- Test: `tests/test_bench.py`

- [ ] **Step 1: Add report tests**

Append to `tests/test_bench.py`:
```python
from trawl.bench import BenchmarkResult, ProviderRun, recommend_routes, render_markdown


def test_recommend_routes_prefers_more_successes_then_lower_latency():
    result = BenchmarkResult(
        runs=[
            ProviderRun(item_id="1", provider="a", capability="search", success=True, latency_ms=50),
            ProviderRun(item_id="2", provider="a", capability="search", success=False),
            ProviderRun(item_id="1", provider="b", capability="search", success=True, latency_ms=20),
            ProviderRun(item_id="2", provider="b", capability="search", success=True, latency_ms=30),
        ]
    )

    assert recommend_routes(result)["search"] == ["b", "a"]


def test_render_markdown_includes_route_snippet():
    result = BenchmarkResult(
        runs=[ProviderRun(item_id="1", provider="exa", capability="search", success=True, latency_ms=20)]
    )

    markdown = render_markdown(result)

    assert "# trawl Benchmark Report" in markdown
    assert 'search = ["exa"]' in markdown
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_bench.py -v`

Expected: FAIL because `recommend_routes` and `render_markdown` do not exist.

- [ ] **Step 3: Implement route recommendation and Markdown rendering**

Append to `src/trawl/bench.py`:
```python
def recommend_routes(result: BenchmarkResult) -> dict[str, list[str]]:
    by_capability: dict[str, dict[str, list[ProviderRun]]] = {}
    for run in result.runs:
        by_capability.setdefault(run.capability, {}).setdefault(run.provider, []).append(run)

    recommendations: dict[str, list[str]] = {}
    for capability, provider_runs in by_capability.items():
        scored = []
        for provider, runs in provider_runs.items():
            successes = sum(1 for run in runs if run.success)
            latencies = [run.latency_ms for run in runs if run.latency_ms is not None]
            avg_latency = sum(latencies) / len(latencies) if latencies else 999999
            scored.append((provider, successes, avg_latency))
        scored.sort(key=lambda item: (-item[1], item[2], item[0]))
        recommendations[capability] = [provider for provider, _, _ in scored]
    return recommendations


def render_markdown(result: BenchmarkResult) -> str:
    routes = recommend_routes(result)
    lines = [
        "# trawl Benchmark Report",
        "",
        "## Summary",
        "",
        f"- Runs: {len(result.runs)}",
        f"- Successes: {sum(1 for run in result.runs if run.success)}",
        "",
        "## Results",
        "",
        "| Item | Capability | Provider | Success | Latency ms | Results | Content chars | Error |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    for run in result.runs:
        lines.append(
            f"| {run.item_id} | {run.capability} | {run.provider} | {run.success} | "
            f"{run.latency_ms or ''} | {run.result_count} | {run.content_length} | {run.error or ''} |"
        )
    lines.extend(["", "## Recommended Route Config", "", "```toml"])
    for capability, providers in routes.items():
        quoted = ", ".join([f'"{provider}"' for provider in providers])
        lines.append(f"{capability} = [{quoted}]")
    lines.extend(["```", "", "## Limitations", "", "- This benchmark uses deterministic local metrics only."])
    return "\n".join(lines)
```

- [ ] **Step 4: Run tests**

Run: `pytest tests/test_bench.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/trawl/bench.py tests/test_bench.py
git commit -m "feat(mvp): add benchmark markdown report"
```

## Task 4: `trawl bench` CLI

**Files:**
- Modify: `src/trawl/cli.py`
- Test: `tests/test_cli_bench.py`
- Create: `examples/workload.json`

- [ ] **Step 1: Add example workload**

`examples/workload.json`:
```json
{
  "items": [
    {
      "id": "search-docs-1",
      "capability": "search",
      "input": "OpenAI structured outputs JSON schema docs",
      "expected_domains": ["openai.com"]
    },
    {
      "id": "scrape-example-1",
      "capability": "scrape",
      "input": "https://example.com",
      "must_include": ["example"]
    }
  ]
}
```

- [ ] **Step 2: Add CLI test**

`tests/test_cli_bench.py`:
```python
from typer.testing import CliRunner

from trawl.cli import app


def test_bench_command_writes_report(tmp_path, monkeypatch):
    workload = tmp_path / "workload.json"
    workload.write_text('{"items":[]}', encoding="utf-8")
    out = tmp_path / "report.md"

    result = CliRunner().invoke(app, ["bench", str(workload), "--out", str(out)])

    assert result.exit_code == 0
    assert out.exists()
    assert "# trawl Benchmark Report" in out.read_text(encoding="utf-8")
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_cli_bench.py -v`

Expected: FAIL because `bench` command does not exist.

- [ ] **Step 4: Add bench command**

Append to `src/trawl/cli.py` before `main()`:
```python
from pathlib import Path as _Path

from trawl.bench import Workload, render_markdown, run_benchmark


@app.command()
def bench(workload_file: _Path, out: _Path = _Path("benchmark-report.md")):
    engine = _engine()
    workload = Workload.load(workload_file)
    result = run_benchmark(workload, engine.adapters)
    out.write_text(render_markdown(result), encoding="utf-8")
    typer.echo(f"wrote {out}")
```

- [ ] **Step 5: Run benchmark CLI tests**

Run: `pytest tests/test_bench.py tests/test_cli_bench.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/trawl/cli.py src/trawl/bench.py tests/test_cli_bench.py examples/workload.json
git commit -m "feat(mvp): add trawl bench command"
```

## Definition Of Done

- `pytest tests/test_bench.py tests/test_cli_bench.py -v` passes.
- `trawl bench examples/workload.json --out report.md` writes a Markdown report when provider keys are configured.
- Benchmark uses deterministic metrics only.
- No LLM judge, cloud benchmark pipeline, public benchmark website, telemetry upload, or `QualityStrategy` is included.

---
[[plans/mvp-1/README|MVP 1 index]] - [[plans/mvp-1/0002-two-provider-adapters|Previous: Provider adapters]] - [[plans/mvp-1/0004-open-source-launch-readiness|Next: Launch readiness]]
