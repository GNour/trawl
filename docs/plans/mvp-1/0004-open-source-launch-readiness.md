---
title: "MVP 1 Slice 4 - Open-Source Launch Readiness Implementation Plan"
tags:
  - type/project
  - status/evergreen
  - topic/backend
  - topic/documentation
  - topic/open-source
  - ai/ready
source: derived from MVP product spec and docs/plans slices 1, 2, 6
created: 2026-07-01
updated: 2026-07-01
---

# MVP 1 Slice 4 - Open-Source Launch Readiness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prepare the open-source MVP for developer use with examples, README, contribution
guidance, CI, and validation gates.

**Architecture:** This slice does not add product runtime features. It hardens packaging, docs,
examples, tests, and launch artifacts so a new developer can install, configure, run, and
benchmark `trawl` locally.

**Tech Stack:** Markdown docs, GitHub Actions, Python packaging, pytest, existing CLI and examples.

**Derived From:** The README and done-check sections in existing Slices 1, 2, and 6, enhanced for
the Lean OSS MVP.

---

## File Structure

```text
README.md
CONTRIBUTING.md
LICENSE
.github/workflows/ci.yml
examples/
  trawl.toml
  workload.json
  benchmark-report.md
docs/plans/mvp-1/
  README.md
```

## Task 1: README Quickstart

**Files:**
- Create or modify: `README.md`

- [ ] **Step 1: Write README with MVP positioning and quickstart**

`README.md`:
````markdown
# trawl

trawl is a local, open-source web-data router for AI agents. Bring your provider keys, expose one
MCP server, and benchmark which provider works best for your workload.

## Who It Is For

trawl is for developers building AI agents, RAG pipelines, coding agents, enrichment workflows,
monitoring tools, or research automation that needs live web data.

## Install

```bash
pip install -e ".[dev]"
```

## Configure

```bash
trawl init
```

Set provider keys:

```bash
export FIRECRAWL_API_KEY="..."
export EXA_API_KEY="..."
```

On Windows PowerShell:

```powershell
$env:FIRECRAWL_API_KEY="..."
$env:EXA_API_KEY="..."
```

## Search

```bash
trawl search "OpenAI structured outputs JSON schema docs"
```

## Scrape

```bash
trawl scrape "https://example.com"
```

## MCP

```bash
trawl mcp
```

Expose the MCP server to an agent client over stdio.

## Benchmark Your Workload

```bash
trawl bench examples/workload.json --out report.md
```

The benchmark writes a local Markdown report with deterministic metrics and a recommended static
route order.

## Current Limits

- Local-only.
- Bring-your-own provider keys.
- Firecrawl and Exa only.
- No hosted service.
- No dashboard.
- No billing.
- No telemetry upload.
- No learned routing model.
- No LLM judge in the benchmark.

## Contributing Providers

Provider adapters live in `src/trawl/providers/`. Each adapter must implement the base adapter
interface, normalize results into `trawl.models`, include mocked HTTP tests, and avoid printing
secrets in errors.
````

- [ ] **Step 2: Verify README commands are represented in tests or examples**

Run: `pytest -v`

Expected: PASS.

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs(mvp): add open-source quickstart"
```

## Task 2: Contribution Guide And License

**Files:**
- Create: `CONTRIBUTING.md`
- Create: `LICENSE`

- [ ] **Step 1: Add contribution guide**

`CONTRIBUTING.md`:
````markdown
# Contributing to trawl

## Scope

MVP 1 accepts changes that improve the local open-source developer tool:

- provider adapters,
- normalized models,
- routing and fallback,
- CLI and MCP surfaces,
- local benchmarks,
- tests and examples.

MVP 1 does not accept cloud control plane, billing, dashboard, telemetry upload, signed leases, or
hosted-service work.

## Provider Adapter Checklist

- Add the adapter under `src/trawl/providers/`.
- Register it in `ADAPTER_REGISTRY`.
- Declare `name` and `capabilities`.
- Normalize search results into `SearchResponse`.
- Normalize scrape results into `Document`.
- Raise `ProviderError` with safe messages.
- Add mocked HTTP tests.
- Add optional live tests gated by environment variables.

## Testing

Run:

```bash
pytest -v
```

Live provider tests require provider API key environment variables and must skip cleanly when keys
are absent.
````

- [ ] **Step 2: Add MIT license**

`LICENSE`:
```text
MIT License

Copyright (c) 2026 trawl contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 3: Commit**

```bash
git add CONTRIBUTING.md LICENSE
git commit -m "docs(mvp): add contributing guide and license"
```

## Task 3: CI

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Add GitHub Actions workflow**

`.github/workflows/ci.yml`:
```yaml
name: ci

on:
  push:
    branches: ["main"]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install
        run: pip install -e ".[dev]"
      - name: Test
        run: pytest -v
```

- [ ] **Step 2: Run the CI command locally**

Run: `pytest -v`

Expected: PASS.

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "ci(mvp): add pytest workflow"
```

## Task 4: Example Benchmark Report

**Files:**
- Create: `examples/benchmark-report.md`

- [ ] **Step 1: Add example report**

`examples/benchmark-report.md`:
````markdown
# trawl Benchmark Report

## Summary

- Runs: 4
- Successes: 3

## Results

| Item | Capability | Provider | Success | Latency ms | Results | Content chars | Error |
|---|---|---|---:|---:|---:|---:|---|
| search-docs-1 | search | exa | True | 220 | 5 | 0 | |
| search-docs-1 | search | firecrawl | True | 410 | 4 | 0 | |
| scrape-example-1 | scrape | firecrawl | True | 550 | 0 | 1256 | |
| scrape-example-1 | scrape | exa | False |  | 0 | 0 | exa scrape failed: provider returned an authentication or request error |

## Recommended Route Config

```toml
search = ["exa", "firecrawl"]
scrape = ["firecrawl", "exa"]
```

## Limitations

- This benchmark uses deterministic local metrics only.
- It does not prove semantic answer quality.
- Run it on your own workload before choosing a provider order.
````

- [ ] **Step 2: Commit**

```bash
git add examples/benchmark-report.md
git commit -m "docs(mvp): add example benchmark report"
```

## Task 5: Final Launch Verification

**Files:**
- Modify: `docs/plans/mvp-1/README.md` if status needs updating after execution.

- [ ] **Step 1: Run full test suite**

Run: `pytest -v`

Expected: PASS.

- [ ] **Step 2: Verify package install in a clean environment**

Run:
```bash
python -m venv .venv-check
.venv-check\Scripts\python -m pip install -e ".[dev]"
.venv-check\Scripts\trawl --help
```

Expected on Windows: `trawl --help` prints CLI help and exits 0.

- [ ] **Step 3: Verify local init**

Run:
```bash
mkdir tmp-mvp-check
cd tmp-mvp-check
..\.venv-check\Scripts\trawl init
```

Expected: creates `trawl.toml`.

- [ ] **Step 4: Verify benchmark with empty workload**

Run:
```bash
powershell -Command "'{\"items\":[]}' | Set-Content -Encoding utf8 workload.json"
..\.venv-check\Scripts\trawl bench workload.json --out report.md
```

Expected: creates `report.md` containing `# trawl Benchmark Report`.

- [ ] **Step 5: Commit launch verification docs**

```bash
git add README.md CONTRIBUTING.md LICENSE .github/workflows/ci.yml examples
git commit -m "docs(mvp): finalize launch readiness"
```

## Definition Of Done

- README includes install, configure, search, scrape, MCP, benchmark, limits, and contribution notes.
- `CONTRIBUTING.md` clearly rejects cloud/platform scope for MVP 1.
- CI runs `pytest -v`.
- examples include config, workload, and benchmark report.
- local verification commands have been run and recorded by the implementer.
- No dashboard, control plane, billing, telemetry upload, signed leases, or hosted service is added.

---
[[plans/mvp-1/README|MVP 1 index]] - [[plans/mvp-1/0003-local-workload-benchmark|Previous: Benchmark]]
