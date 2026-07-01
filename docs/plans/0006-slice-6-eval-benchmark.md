---
title: "Slice 6 — Eval Harness + Public Benchmark + QualityStrategy (the hero) Implementation Plan"
tags:
  - type/project
  - status/todo
  - topic/ai
  - topic/backend
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# Slice 6 — Eval Harness + Public Benchmark + QualityStrategy (the hero) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the **offline evaluation harness** that scores each provider's search quality per category with an LLM judge, publishes a **benchmark** (JSON + markdown), and ships **`QualityStrategy`** so the engine can route by benchmark-proven quality — the v1 hero, and the cold-start solution for routing intelligence ([[decisions/0013-quality-signal|ADR-0013]]).

**Architecture:** The harness runs golden query sets across providers, scores each provider's results with a pluggable **`Judge`** (default `AnthropicJudge`; `FakeJudge` for offline tests), and aggregates into a `Benchmark`. The harness + judge + benchmark builder are **closed/cloud** (`trawl_cloud/bench/`, per [[decisions/0016-open-core|ADR-0016]]). **`QualityStrategy`** is **open** (`src/trawl/routing/`): it consumes the published `benchmark.json` behind the Slice 1 `RoutingStrategy` interface — **no LLM in the hot path**. The engine selects it via a `routing.strategy = "quality"` config switch.

**Tech Stack:** Builds on Slices 1–3. Adds the **Anthropic SDK** (`anthropic`) for the judge. The judge uses `client.messages.parse(..., output_format=RelevanceScore)` (structured output). Tests use `FakeJudge` + fake adapters — fully offline, no network or API key.

**Prerequisite:** Slices 1–3 implemented (the harness imports `trawl.adapters` and lives alongside `trawl_cloud`). Slice 2's adapters (Exa/Firecrawl/Serper/Tavily) are what the benchmark ranks.

**Model recommendation (judge):** `claude-haiku-4-5` ($1/$5 per MTok) is the right model for this cheap, high-volume relevance-scoring task. The code default is `claude-opus-4-8` (per Anthropic SDK guidance); set `--judge-model claude-haiku-4-5` for real benchmark runs to control cost. Model IDs are exact strings — never append date suffixes.

**Scope note:** Out of scope: `LLMStrategy` (per-query categorization at request time — Phase 2), provider-category routing input, continuous re-benchmarking schedules, publishing the benchmark to a public website (we emit the markdown artifact; hosting is later).

---

## File Structure

```
pyproject.toml                          # MODIFY — add [eval] extra: anthropic
src/trawl/
  routing/quality.py                    # NEW (open) — QualityStrategy
  config.py                             # MODIFY (open) — RoutingConfig: strategy, benchmark_path, category
  engine.py                             # MODIFY (open) — select QualityStrategy when configured
src/trawl_cloud/bench/
  __init__.py                           # NEW (closed)
  models.py                             # RelevanceScore, EvalRecord, ProviderStat, Benchmark
  judge.py                              # Judge protocol, FakeJudge, AnthropicJudge
  golden_sets.py                        # load_golden_sets()
  golden_sets.json                      # seed golden query sets per category
  harness.py                            # run_eval(adapters, judge, golden) -> list[EvalRecord]
  benchmark.py                          # build_benchmark(records) -> Benchmark; render_markdown(bm) -> str
  cli.py                                # python -m trawl_cloud.bench  (run | show)
tests/
  test_bench_judge.py
  test_bench_golden_sets.py
  test_bench_harness.py
  test_bench_benchmark.py
  test_quality_strategy.py
  test_engine_quality.py
  test_bench_cli.py
```

---

### Task 1: Bench models + Judge (protocol, FakeJudge, AnthropicJudge)

**Files:**
- Modify: `pyproject.toml`
- Create: `src/trawl_cloud/bench/__init__.py`, `src/trawl_cloud/bench/models.py`, `src/trawl_cloud/bench/judge.py`
- Test: `tests/test_bench_judge.py`

- [ ] **Step 1: Add the eval dependency**

In `pyproject.toml`, add an `eval` group under `[project.optional-dependencies]`:
```toml
eval = ["anthropic>=0.40"]
```

Run: `pip install -e ".[dev,cloud,eval]"`
Expected: installs `anthropic` (pydantic already present).

- [ ] **Step 2: Write the failing test**

`tests/test_bench_judge.py`:
```python
from trawl.models import SearchResult
from trawl_cloud.bench.judge import AnthropicJudge, FakeJudge
from trawl_cloud.bench.models import RelevanceScore


def _results(provider):
    return [SearchResult(title="T", url="https://e.com", snippet="s", provider=provider)]


def test_fake_judge_scores_by_provider():
    judge = FakeJudge(by_provider={"exa": 0.9, "tavily": 0.4}, default=0.1)
    assert judge.score("q", _results("exa")).score == 0.9
    assert judge.score("q", _results("tavily")).score == 0.4
    assert judge.score("q", _results("unknown")).score == 0.1


def test_fake_judge_empty_results_returns_zero():
    assert FakeJudge().score("q", []).score == 0.0


def test_anthropic_judge_calls_parse_and_returns_score():
    captured = {}

    class _Resp:
        parsed_output = RelevanceScore(score=0.75, reason="good")

    class _Messages:
        def parse(self, **kwargs):
            captured.update(kwargs)
            return _Resp()

    class _Client:
        messages = _Messages()

    judge = AnthropicJudge(model="claude-haiku-4-5", client=_Client())
    out = judge.score("best vector db", _results("exa"))
    assert out.score == 0.75
    assert captured["model"] == "claude-haiku-4-5"
    assert captured["output_format"] is RelevanceScore
    # the query and a result title must appear in the prompt
    sent = captured["messages"][0]["content"]
    assert "best vector db" in sent and "https://e.com" in sent
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_bench_judge.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl_cloud.bench'`.

- [ ] **Step 4: Write the implementation**

`src/trawl_cloud/bench/__init__.py`:
```python
# Closed/cloud benchmark pipeline (ADR-0016). Depends on the open `trawl` package.
```

`src/trawl_cloud/bench/models.py`:
```python
from __future__ import annotations

from pydantic import BaseModel, Field


class RelevanceScore(BaseModel):
    # No numeric constraints: structured outputs don't support min/max (SDK strips them).
    score: float
    reason: str = ""


class EvalRecord(BaseModel):
    provider: str
    category: str
    query: str
    score: float
    latency_ms: int
    success: bool


class ProviderStat(BaseModel):
    provider: str
    mean_score: float
    samples: int
    mean_latency_ms: int


class Benchmark(BaseModel):
    # category -> provider stats, sorted best-first by mean_score
    categories: dict[str, list[ProviderStat]] = Field(default_factory=dict)
```

`src/trawl_cloud/bench/judge.py`:
```python
from __future__ import annotations

from typing import Protocol

from trawl.models import SearchResult

from .models import RelevanceScore

_PROMPT = """You are evaluating web search result quality.

Query: {query}

Results:
{results}

Rate how well these results answer the query, from 0.0 (irrelevant) to 1.0
(perfectly relevant and complete). Return a score and a one-sentence reason."""


def _render_results(results: list[SearchResult]) -> str:
    if not results:
        return "(no results)"
    return "\n".join(
        f"{i}. {r.title}\n   {r.url}\n   {r.snippet[:200]}"
        for i, r in enumerate(results, 1)
    )


class Judge(Protocol):
    def score(self, query: str, results: list[SearchResult]) -> RelevanceScore: ...


class FakeJudge:
    """Deterministic judge for tests. Scores by the provider of the first result."""

    def __init__(self, by_provider: dict[str, float] | None = None, default: float = 0.5) -> None:
        self.by_provider = by_provider or {}
        self.default = default

    def score(self, query: str, results: list[SearchResult]) -> RelevanceScore:
        if not results:
            return RelevanceScore(score=0.0, reason="no results")
        value = self.by_provider.get(results[0].provider, self.default)
        return RelevanceScore(score=value, reason="fake")


class AnthropicJudge:
    """LLM-as-judge using the Anthropic SDK structured-output parse helper."""

    def __init__(self, model: str = "claude-opus-4-8", client=None) -> None:
        self.model = model
        if client is None:
            import anthropic

            client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
        self._client = client

    def score(self, query: str, results: list[SearchResult]) -> RelevanceScore:
        prompt = _PROMPT.format(query=query, results=_render_results(results))
        resp = self._client.messages.parse(
            model=self.model,
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}],
            output_format=RelevanceScore,
        )
        return resp.parsed_output
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_bench_judge.py -v`
Expected: PASS (3 passed).

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml src/trawl_cloud/bench/__init__.py src/trawl_cloud/bench/models.py src/trawl_cloud/bench/judge.py tests/test_bench_judge.py
git commit -m "feat(bench): add eval models and Judge (Fake + Anthropic LLM judge)"
```

---

### Task 2: Golden query sets

**Files:**
- Create: `src/trawl_cloud/bench/golden_sets.json`, `src/trawl_cloud/bench/golden_sets.py`
- Test: `tests/test_bench_golden_sets.py`

- [ ] **Step 1: Write the failing test**

`tests/test_bench_golden_sets.py`:
```python
from trawl_cloud.bench.golden_sets import load_golden_sets


def test_bundled_golden_sets_load():
    sets = load_golden_sets()
    assert isinstance(sets, dict)
    assert "web" in sets
    assert all(isinstance(v, list) and v for v in sets.values())


def test_load_from_path(tmp_path):
    p = tmp_path / "g.json"
    p.write_text('{"finance": ["etf expense ratio"]}', encoding="utf-8")
    assert load_golden_sets(p) == {"finance": ["etf expense ratio"]}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_bench_golden_sets.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl_cloud.bench.golden_sets'`.

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/bench/golden_sets.json`:
```json
{
  "web": ["best vector database 2026", "how does TLS 1.3 work"],
  "finance": ["nvidia q3 2025 earnings summary", "what is an ETF expense ratio"],
  "software": ["python asyncio gather vs wait", "rust borrow checker explained"],
  "news": ["latest EU AI regulation", "most recent SpaceX Starship launch"]
}
```

`src/trawl_cloud/bench/golden_sets.py`:
```python
from __future__ import annotations

import json
from pathlib import Path


def load_golden_sets(path: Path | None = None) -> dict[str, list[str]]:
    """category -> list of golden queries. Defaults to the bundled seed set."""
    path = path or (Path(__file__).parent / "golden_sets.json")
    return json.loads(path.read_text(encoding="utf-8"))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_bench_golden_sets.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/bench/golden_sets.json src/trawl_cloud/bench/golden_sets.py tests/test_bench_golden_sets.py
git commit -m "feat(bench): add golden query sets per category"
```

---

### Task 3: Eval harness

**Files:**
- Create: `src/trawl_cloud/bench/harness.py`
- Test: `tests/test_bench_harness.py`

- [ ] **Step 1: Write the failing test**

`tests/test_bench_harness.py`:
```python
from trawl.adapters.base import BaseAdapter, SCRAPE, SEARCH
from trawl.errors import ProviderError
from trawl.models import SearchResponse, SearchResult
from trawl_cloud.bench.harness import run_eval
from trawl_cloud.bench.judge import FakeJudge


class _Adapter(BaseAdapter):
    def __init__(self, name, *, fail=False):
        self.name = name
        self.capabilities = frozenset({SEARCH})
        self._fail = fail

    def search(self, query, *, max_results=5):
        if self._fail:
            raise ProviderError(self.name, "down")
        return SearchResponse(
            query=query, provider=self.name, latency_ms=10,
            results=[SearchResult(title="t", url="u", provider=self.name)],
        )


class _ScrapeOnly(BaseAdapter):
    name = "scrapeonly"
    capabilities = frozenset({SCRAPE})

    def __init__(self):
        pass


GOLDEN = {"web": ["q1", "q2"], "finance": ["q3"]}


def test_run_eval_produces_record_per_provider_query():
    adapters = {"exa": _Adapter("exa"), "tavily": _Adapter("tavily")}
    judge = FakeJudge(by_provider={"exa": 0.9, "tavily": 0.5})
    records = run_eval(adapters, judge, GOLDEN)
    # 2 providers x 3 queries = 6 records
    assert len(records) == 6
    exa = [r for r in records if r.provider == "exa"]
    assert all(r.score == 0.9 and r.success for r in exa)
    assert {r.category for r in records} == {"web", "finance"}


def test_run_eval_records_provider_failure_as_unsuccessful():
    adapters = {"boom": _Adapter("boom", fail=True)}
    records = run_eval(adapters, FakeJudge(), {"web": ["q1"]})
    assert len(records) == 1
    assert records[0].success is False
    assert records[0].score == 0.0


def test_run_eval_skips_non_search_providers():
    records = run_eval({"scrapeonly": _ScrapeOnly()}, FakeJudge(), {"web": ["q1"]})
    assert records == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_bench_harness.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl_cloud.bench.harness'`.

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/bench/harness.py`:
```python
from __future__ import annotations

from collections.abc import Mapping

from trawl.adapters.base import SEARCH, BaseAdapter
from trawl.errors import ProviderError

from .judge import Judge
from .models import EvalRecord


def run_eval(
    adapters: Mapping[str, BaseAdapter],
    judge: Judge,
    golden: Mapping[str, list[str]],
    *,
    top_k: int = 3,
) -> list[EvalRecord]:
    """Run every search-capable adapter over the golden sets and score each
    response with the judge. Offline-deterministic when given a FakeJudge."""
    records: list[EvalRecord] = []
    for category, queries in golden.items():
        for query in queries:
            for name, adapter in adapters.items():
                if SEARCH not in adapter.capabilities:
                    continue
                try:
                    resp = adapter.search(query, max_results=top_k)
                except ProviderError:
                    records.append(EvalRecord(
                        provider=name, category=category, query=query,
                        score=0.0, latency_ms=0, success=False,
                    ))
                    continue
                rating = judge.score(query, resp.results)
                records.append(EvalRecord(
                    provider=name, category=category, query=query,
                    score=rating.score, latency_ms=resp.latency_ms, success=True,
                ))
    return records
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_bench_harness.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/bench/harness.py tests/test_bench_harness.py
git commit -m "feat(bench): add eval harness running providers over golden sets"
```

---

### Task 4: Benchmark builder + markdown renderer

**Files:**
- Create: `src/trawl_cloud/bench/benchmark.py`
- Test: `tests/test_bench_benchmark.py`

- [ ] **Step 1: Write the failing test**

`tests/test_bench_benchmark.py`:
```python
from trawl_cloud.bench.benchmark import build_benchmark, render_markdown
from trawl_cloud.bench.models import EvalRecord


def _rec(provider, category, score, latency=10, success=True):
    return EvalRecord(provider=provider, category=category, query="q",
                      score=score, latency_ms=latency, success=success)


def test_build_benchmark_ranks_by_mean_score_and_adds_overall():
    records = [
        _rec("exa", "web", 0.9), _rec("exa", "web", 0.7),
        _rec("tavily", "web", 0.5),
        _rec("tavily", "finance", 0.8), _rec("exa", "finance", 0.4),
    ]
    bm = build_benchmark(records)
    # web: exa mean 0.8 > tavily 0.5
    web = bm.categories["web"]
    assert [s.provider for s in web] == ["exa", "tavily"]
    assert web[0].mean_score == 0.8
    assert web[0].samples == 2
    # overall aggregates every record per provider: exa mean (0.9,0.7,0.4)=0.666..; tavily (0.5,0.8)=0.65
    overall = {s.provider: s for s in bm.categories["overall"]}
    assert round(overall["exa"].mean_score, 3) == 0.667
    assert bm.categories["overall"][0].provider == "exa"  # sorted best-first


def test_failed_records_count_as_zero_in_mean():
    bm = build_benchmark([_rec("boom", "web", 0.0, success=False), _rec("boom", "web", 1.0)])
    assert bm.categories["web"][0].mean_score == 0.5
    assert bm.categories["web"][0].samples == 2


def test_render_markdown_has_a_section_per_category():
    bm = build_benchmark([_rec("exa", "web", 0.9)])
    md = render_markdown(bm)
    assert "# The Web-Data Provider Benchmark" in md
    assert "## web" in md
    assert "## overall" in md
    assert "exa" in md
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_bench_benchmark.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl_cloud.bench.benchmark'`.

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/bench/benchmark.py`:
```python
from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from .models import Benchmark, EvalRecord, ProviderStat


def _stats_for(records: Sequence[EvalRecord]) -> list[ProviderStat]:
    by_provider: dict[str, list[EvalRecord]] = defaultdict(list)
    for r in records:
        by_provider[r.provider].append(r)
    stats = [
        ProviderStat(
            provider=name,
            mean_score=sum(r.score for r in rs) / len(rs),
            samples=len(rs),
            mean_latency_ms=round(sum(r.latency_ms for r in rs) / len(rs)),
        )
        for name, rs in by_provider.items()
    ]
    stats.sort(key=lambda s: s.mean_score, reverse=True)
    return stats


def build_benchmark(records: Sequence[EvalRecord]) -> Benchmark:
    by_category: dict[str, list[EvalRecord]] = defaultdict(list)
    for r in records:
        by_category[r.category].append(r)
    categories = {cat: _stats_for(rs) for cat, rs in by_category.items()}
    categories["overall"] = _stats_for(list(records))
    return Benchmark(categories=categories)


def render_markdown(benchmark: Benchmark) -> str:
    lines = ["# The Web-Data Provider Benchmark", ""]
    # "overall" last so per-category sections read first
    cats = [c for c in benchmark.categories if c != "overall"] + ["overall"]
    for cat in cats:
        stats = benchmark.categories.get(cat, [])
        lines += [f"## {cat}", "", "| Rank | Provider | Mean score | Samples | Mean latency |",
                  "|---|---|---|---|---|"]
        for i, s in enumerate(stats, 1):
            lines.append(f"| {i} | {s.provider} | {s.mean_score:.3f} | {s.samples} | {s.mean_latency_ms}ms |")
        lines.append("")
    return "\n".join(lines)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_bench_benchmark.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/bench/benchmark.py tests/test_bench_benchmark.py
git commit -m "feat(bench): aggregate eval records into a ranked benchmark + markdown"
```

---

### Task 5: QualityStrategy (open engine)

**Files:**
- Create: `src/trawl/routing/quality.py`
- Test: `tests/test_quality_strategy.py`

- [ ] **Step 1: Write the failing test**

`tests/test_quality_strategy.py`:
```python
import json

from trawl.routing.quality import QualityStrategy
from trawl.routing.strategy import RoutingStrategy


def test_is_routing_strategy():
    assert isinstance(QualityStrategy({"overall": ["a"]}), RoutingStrategy)


def test_orders_available_by_category_ranking():
    s = QualityStrategy({"web": ["exa", "tavily", "firecrawl"]}, category="web")
    assert s.plan("search", ["firecrawl", "exa", "tavily"]) == ["exa", "tavily", "firecrawl"]


def test_falls_back_to_overall_when_category_missing():
    s = QualityStrategy({"overall": ["tavily", "exa"]}, category="finance")
    assert s.plan("search", ["exa", "tavily"]) == ["tavily", "exa"]


def test_appends_unranked_available_at_end():
    s = QualityStrategy({"overall": ["exa"]}, category="overall")
    plan = s.plan("search", ["serper", "exa"])
    assert plan[0] == "exa"
    assert set(plan) == {"exa", "serper"}


def test_from_benchmark_file(tmp_path):
    bm = {"categories": {
        "overall": [{"provider": "exa", "mean_score": 0.9, "samples": 2, "mean_latency_ms": 10},
                    {"provider": "tavily", "mean_score": 0.5, "samples": 2, "mean_latency_ms": 10}],
    }}
    p = tmp_path / "benchmark.json"
    p.write_text(json.dumps(bm), encoding="utf-8")
    s = QualityStrategy.from_benchmark_file(p, category="overall")
    assert s.plan("search", ["tavily", "exa"]) == ["exa", "tavily"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_quality_strategy.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.routing.quality'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/routing/quality.py`:
```python
from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path

from .strategy import RoutingStrategy


class QualityStrategy(RoutingStrategy):
    """Order providers by benchmark-proven quality. No LLM in the hot path —
    rankings are precomputed by the offline benchmark pipeline (ADR-0013)."""

    def __init__(self, rankings: Mapping[str, Sequence[str]], category: str = "overall") -> None:
        # rankings: category -> provider names, best-first
        self.rankings = {k: list(v) for k, v in rankings.items()}
        self.category = category

    def plan(self, capability: str, available: Sequence[str]) -> list[str]:
        order = self.rankings.get(self.category) or self.rankings.get("overall") or []
        available_set = set(available)
        ranked = [p for p in order if p in available_set]
        ranked_set = set(ranked)
        rest = [p for p in available if p not in ranked_set]
        return ranked + rest

    @classmethod
    def from_benchmark_file(cls, path: str | Path, category: str = "overall") -> "QualityStrategy":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        rankings = {
            cat: [stat["provider"] for stat in stats]  # benchmark stores them best-first
            for cat, stats in data.get("categories", {}).items()
        }
        return cls(rankings, category=category)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_quality_strategy.py -v`
Expected: PASS (5 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/routing/quality.py tests/test_quality_strategy.py
git commit -m "feat: add QualityStrategy consuming the benchmark (no LLM in hot path)"
```

---

### Task 6: Wire QualityStrategy into the engine via config

**Files:**
- Modify: `src/trawl/config.py` (`RoutingConfig`)
- Modify: `src/trawl/engine.py` (strategy selection)
- Test: `tests/test_engine_quality.py`

- [ ] **Step 1: Write the failing test**

`tests/test_engine_quality.py`:
```python
import json

import pytest

from trawl import engine as engine_mod
from trawl.adapters.base import BaseAdapter, SEARCH
from trawl.engine import Engine
from trawl.models import SearchResponse, SearchResult
from trawl.routing.quality import QualityStrategy


class _Fake(BaseAdapter):
    def __init__(self, api_key, name):
        self.api_key = api_key
        self.name = name
        self.capabilities = frozenset({SEARCH})

    def search(self, query, *, max_results=5):
        return SearchResponse(query=query, provider=self.name, latency_ms=1,
                              results=[SearchResult(title="t", url="u", provider=self.name)])


def test_from_config_uses_quality_strategy(tmp_path, monkeypatch):
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "exa", lambda k: _Fake(k, "exa"))
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "tavily", lambda k: _Fake(k, "tavily"))
    monkeypatch.setenv("EXA_KEY", "k")
    monkeypatch.setenv("TAVILY_KEY", "k")
    bm = {"categories": {"overall": [
        {"provider": "exa", "mean_score": 0.9, "samples": 1, "mean_latency_ms": 1},
        {"provider": "tavily", "mean_score": 0.4, "samples": 1, "mean_latency_ms": 1}]}}
    bpath = tmp_path / "benchmark.json"
    bpath.write_text(json.dumps(bm), encoding="utf-8")
    cfg = tmp_path / "config.toml"
    cfg.write_text(
        '[providers.tavily]\nenabled = true\napi_key_env = "TAVILY_KEY"\n'
        '[providers.exa]\nenabled = true\napi_key_env = "EXA_KEY"\n'
        f'[routing]\nstrategy = "quality"\nbenchmark_path = "{bpath.as_posix()}"\n',
        encoding="utf-8",
    )
    eng = Engine.from_config(cfg, emit=None)
    assert isinstance(eng.executor.strategy, QualityStrategy)
    # quality ranking puts exa first regardless of config order
    assert eng.search("hi").provider == "exa"


def test_default_strategy_is_priority(tmp_path, monkeypatch):
    from trawl.routing.strategy import PriorityStrategy
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "tavily", lambda k: _Fake(k, "tavily"))
    monkeypatch.setenv("TAVILY_KEY", "k")
    cfg = tmp_path / "config.toml"
    cfg.write_text('[providers.tavily]\nenabled = true\napi_key_env = "TAVILY_KEY"\n', encoding="utf-8")
    eng = Engine.from_config(cfg, emit=None)
    assert isinstance(eng.executor.strategy, PriorityStrategy)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_engine_quality.py -v`
Expected: FAIL — `RoutingConfig` has no `strategy`/`benchmark_path` fields (validation/attribute error), and the engine always builds `PriorityStrategy`.

- [ ] **Step 3: Update `RoutingConfig` in `src/trawl/config.py`**

Replace the `RoutingConfig` class with:
```python
class RoutingConfig(BaseModel):
    order: list[str] = Field(default_factory=list)
    strategy: str = "priority"          # "priority" | "quality"
    benchmark_path: str | None = None   # required when strategy == "quality"
    category: str = "overall"           # benchmark category for quality routing
```

- [ ] **Step 4: Update strategy selection in `src/trawl/engine.py`**

Add the import near the other routing import:
```python
from .routing.quality import QualityStrategy
```

In `Engine.from_config`, replace the strategy/executor construction:
```python
        order = config.routing.order or list(adapters.keys())
        executor = Executor(adapters, PriorityStrategy(order), emit=emit)
```
with:
```python
        order = config.routing.order or list(adapters.keys())
        if config.routing.strategy == "quality" and config.routing.benchmark_path:
            strategy = QualityStrategy.from_benchmark_file(
                config.routing.benchmark_path, category=config.routing.category
            )
        else:
            strategy = PriorityStrategy(order)
        executor = Executor(adapters, strategy, emit=emit)
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_engine_quality.py tests/test_engine.py -v`
Expected: PASS — quality path works and the Slice 1 priority default is unchanged.

- [ ] **Step 6: Commit**

```bash
git add src/trawl/config.py src/trawl/engine.py tests/test_engine_quality.py
git commit -m "feat: engine selects QualityStrategy when routing.strategy = quality"
```

---

### Task 7: Bench CLI (`run` / `show`) + end-to-end

**Files:**
- Create: `src/trawl_cloud/bench/cli.py`
- Test: `tests/test_bench_cli.py`

- [ ] **Step 1: Write the failing test**

`tests/test_bench_cli.py`:
```python
import json

from trawl_cloud.bench.cli import main
from trawl_cloud.bench.benchmark import build_benchmark
from trawl_cloud.bench.models import EvalRecord


def test_show_renders_markdown_from_benchmark_file(tmp_path, capsys):
    bm = build_benchmark([EvalRecord(provider="exa", category="web", query="q",
                                     score=0.9, latency_ms=10, success=True)])
    p = tmp_path / "benchmark.json"
    p.write_text(bm.model_dump_json(), encoding="utf-8")
    rc = main(["show", "--benchmark", str(p)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "The Web-Data Provider Benchmark" in out
    assert "exa" in out


def test_run_writes_benchmark_and_markdown_with_injected_deps(tmp_path):
    # `run` is exercised here through its testable core: build from records.
    from trawl.adapters.base import BaseAdapter, SEARCH
    from trawl.models import SearchResponse, SearchResult
    from trawl_cloud.bench.cli import run_and_write
    from trawl_cloud.bench.judge import FakeJudge

    class _A(BaseAdapter):
        def __init__(self, name):
            self.name = name
            self.capabilities = frozenset({SEARCH})

        def search(self, query, *, max_results=5):
            return SearchResponse(query=query, provider=self.name, latency_ms=5,
                                  results=[SearchResult(title="t", url="u", provider=self.name)])

    out_json = tmp_path / "benchmark.json"
    out_md = tmp_path / "benchmark.md"
    run_and_write(
        adapters={"exa": _A("exa")},
        judge=FakeJudge(by_provider={"exa": 0.8}),
        golden={"web": ["q1"]},
        out_json=out_json,
        out_md=out_md,
    )
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["categories"]["overall"][0]["provider"] == "exa"
    assert "exa" in out_md.read_text(encoding="utf-8")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_bench_cli.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl_cloud.bench.cli'`.

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/bench/cli.py`:
```python
from __future__ import annotations

import argparse
import os
from collections.abc import Mapping
from pathlib import Path

from trawl.adapters import ADAPTER_REGISTRY
from trawl.adapters.base import BaseAdapter

from .benchmark import build_benchmark, render_markdown
from .golden_sets import load_golden_sets
from .harness import run_eval
from .judge import AnthropicJudge, Judge, FakeJudge
from .models import Benchmark

# Provider -> env var holding its API key (for real `run`).
_KEY_ENV = {
    "tavily": "TAVILY_API_KEY",
    "exa": "EXA_API_KEY",
    "firecrawl": "FIRECRAWL_API_KEY",
    "serper": "SERPER_API_KEY",
}


def _adapters_from_env() -> dict[str, BaseAdapter]:
    adapters: dict[str, BaseAdapter] = {}
    for name, env in _KEY_ENV.items():
        key = os.environ.get(env)
        if key and name in ADAPTER_REGISTRY:
            adapters[name] = ADAPTER_REGISTRY[name](key)
    return adapters


def run_and_write(
    *,
    adapters: Mapping[str, BaseAdapter],
    judge: Judge,
    golden: Mapping[str, list[str]],
    out_json: Path,
    out_md: Path,
) -> Benchmark:
    records = run_eval(adapters, judge, golden)
    benchmark = build_benchmark(records)
    out_json.write_text(benchmark.model_dump_json(indent=2), encoding="utf-8")
    out_md.write_text(render_markdown(benchmark), encoding="utf-8")
    return benchmark


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="trawl-bench")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run_p = sub.add_parser("run", help="Run the eval harness and write the benchmark.")
    run_p.add_argument("--judge-model", default="claude-opus-4-8",
                       help="Anthropic model for the judge (use claude-haiku-4-5 for cheap runs).")
    run_p.add_argument("--out-json", default="benchmark.json")
    run_p.add_argument("--out-md", default="benchmark.md")
    run_p.add_argument("--fake-judge", action="store_true",
                       help="Use a deterministic fake judge (no API calls); for smoke tests.")

    show_p = sub.add_parser("show", help="Render an existing benchmark.json as markdown.")
    show_p.add_argument("--benchmark", default="benchmark.json")

    args = parser.parse_args(argv)

    if args.cmd == "run":
        adapters = _adapters_from_env()
        if not adapters:
            print("error: no provider API keys in env (set TAVILY_API_KEY, EXA_API_KEY, ...)")
            return 1
        judge: Judge = FakeJudge() if args.fake_judge else AnthropicJudge(model=args.judge_model)
        run_and_write(
            adapters=adapters, judge=judge, golden=load_golden_sets(),
            out_json=Path(args.out_json), out_md=Path(args.out_md),
        )
        print(f"wrote {args.out_json} and {args.out_md}")
        return 0

    if args.cmd == "show":
        bm = Benchmark.model_validate_json(Path(args.benchmark).read_text(encoding="utf-8"))
        print(render_markdown(bm))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_bench_cli.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Run the full suite**

Run: `pytest -v`
Expected: PASS — Slices 1–4 + 6 all green.

- [ ] **Step 6: Commit**

```bash
git add src/trawl_cloud/bench/cli.py tests/test_bench_cli.py
git commit -m "feat(bench): add run/show CLI; full eval->benchmark->markdown pipeline"
```

---

## Definition of done (Slice 6)

- `pytest -v` fully green.
- `python -m trawl_cloud.bench run --judge-model claude-haiku-4-5` produces `benchmark.json` + `benchmark.md` from live provider keys; `--fake-judge` produces them offline.
- `python -m trawl_cloud.bench show` renders the published benchmark as "The Web-Data Provider Benchmark" markdown.
- Setting `routing.strategy = "quality"` + `benchmark_path` makes the engine route by benchmark-proven quality, with **no LLM in the hot path** — the ranking is precomputed.
- The open/closed line holds: `QualityStrategy` ships in the open `trawl` package and only reads a JSON artifact; the harness + judge + benchmark builder are closed in `trawl_cloud/bench/`.

## Self-review notes (author checklist run against the spec)

- **Spec coverage:** offline eval harness ✓ (Task 3), LLM judge ✓ (Task 1), golden sets per category ✓ (Task 2), public benchmark (JSON + markdown "The Web-Data Provider Benchmark") ✓ (Task 4, 7), `QualityStrategy` behind the strategy interface, no LLM in hot path ✓ (Task 5), engine wiring ✓ (Task 6). Matches [[decisions/0013-quality-signal|ADR-0013]] and the §1A hero positioning.
- **Placeholder scan:** none — all code/test steps complete.
- **Type consistency:** `RelevanceScore`/`EvalRecord`/`ProviderStat`/`Benchmark`, `Judge.score(query, results) -> RelevanceScore`, `run_eval`, `build_benchmark`/`render_markdown`, `QualityStrategy(rankings, category)` + `from_benchmark_file`, and the `RoutingConfig` additions (`strategy`/`benchmark_path`/`category`) are consistent across tasks. The benchmark JSON shape written by `build_benchmark` is exactly what `QualityStrategy.from_benchmark_file` reads.
- **Anthropic SDK:** `client.messages.parse(model=..., max_tokens=..., messages=[...], output_format=RelevanceScore)` per current SDK guidance; model IDs are exact (`claude-opus-4-8` default, `claude-haiku-4-5` recommended for cost); `RelevanceScore.score` carries no numeric constraints (structured outputs don't support min/max). The live judge path is exercised offline via an injected fake client.
- **Open/closed boundary:** the closed `trawl_cloud.bench` imports the open `trawl` package (adapters, models, routing interface); the open package never imports `trawl_cloud`. Verified by the import directions in every file above.

---
[[plans/README|Plans index]] · [[plans/0003-slice-3-control-plane|Slice 3]] · [[decisions/0013-quality-signal|ADR-0013]] · [[01-strategy|Strategy]]
