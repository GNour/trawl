from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, Field

from trawl.errors import ProviderError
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
    def load(cls, path: Path | str) -> Workload:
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
                    text = " ".join(
                        result.title + " " + result.snippet for result in response.results
                    )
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
                elif item.capability == "crawl":
                    raise ProviderError(provider, "crawl", "crawl benchmarking not yet supported")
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
            f"{run.latency_ms or ''} | {run.result_count} | {run.content_length} | "
            f"{run.error or ''} |"
        )
    lines.extend(["", "## Recommended Route Config", "", "```toml"])
    for capability, providers in routes.items():
        quoted = ", ".join([f'"{provider}"' for provider in providers])
        lines.append(f"{capability} = [{quoted}]")
    lines.extend(
        ["```", "", "## Limitations", "", "- This benchmark uses deterministic local metrics only."]
    )
    return "\n".join(lines)
