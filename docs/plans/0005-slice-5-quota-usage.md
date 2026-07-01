---
title: "Slice 5 — Quota Tracker + QuotaAwareStrategy + Usage Reporting Implementation Plan"
tags:
  - type/project
  - status/todo
  - topic/backend
  - topic/system-design
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# Slice 5 — Quota Tracker + QuotaAwareStrategy + Usage Reporting Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the free-tier-draining hero feature — **ordered, quota-aware routing** ([[decisions/0010-quota-routing|ADR-0010]]) — plus the **usage-reporting** spine to the control plane. A local **`QuotaTracker`** counts calls per provider per window; **`QuotaAwareStrategy`** demotes over-quota providers; a **`UsageReporter`** ships usage events to the cloud (the resale seam, built day-one).

**Architecture:** `QuotaTracker` persists a per-provider counter to `~/.trawl/quota.json`, with window reset (day/month). `QuotaAwareStrategy` **wraps** the base strategy (Priority or Quality) behind the Slice 1 `RoutingStrategy` interface — it reorders the base plan, demoting providers at/over their cap to the end (best-effort: still tried last, never hard-dropped). The engine increments the tracker from the executor's existing `UsageEvent` emit (no hot-path latency — local file). The `UsageReporter` buffers `UsageEvent`s and flushes to the control plane's new `/v1/usage` endpoint; offline-tolerant (keeps the buffer on failure). Quota counts are **eventually consistent** across devices (local counter is authoritative; cloud aggregate is for dashboards) — accepted per [[decisions/0005-data-path|ADR-0005]].

**Tech Stack:** Builds on Slices 1, 3, 4. No new dependencies — stdlib `json`/`datetime` (tracker), `httpx` (reporting via the Slice 4 `CloudClient`), SQLModel (cloud ingest), `respx`/`TestClient` (tests).

**Prerequisite:** Slices 1, 3, 4 implemented. Slice 6 is independent; if Slice 6 landed first, this slice wraps its `QualityStrategy` (Task 3 handles both cases).

**Scope note:** Out of scope: per-provider real-balance polling (we count locally against a user-declared cap, per [[decisions/0010-quota-routing|ADR-0010]]); cross-device aggregate *enforcement* (cloud summary is read-only/dashboards this slice); billing/leases (Slice 7).

---

## File Structure

```
src/trawl/
  quota.py                       # NEW (open) — QuotaTracker (local persisted counter + window reset)
  routing/quota.py               # NEW (open) — QuotaAwareStrategy (wraps a base strategy)
  config.py                      # MODIFY (open) — ProviderConfig: quota_limit, quota_window
  engine.py                      # MODIFY (open) — build caps, wrap strategy, record on emit
  cloud_client.py                # MODIFY (open) — CloudClient.report_usage()
  usage_reporter.py              # NEW (open) — buffers UsageEvent, flushes to control plane
src/trawl_cloud/
  models.py                      # MODIFY (closed) — UsageEventRecord
  routers/usage.py               # NEW (closed) — POST /v1/usage, GET /v1/usage/summary
  app.py                         # MODIFY (closed) — include usage router
tests/
  test_quota_tracker.py
  test_quota_strategy.py
  test_engine_quota.py
  test_usage_reporter.py
  cloud/test_usage.py
README.md                        # MODIFY — quota config + usage docs
```

---

### Task 1: QuotaTracker (local persisted counter + window reset)

**Files:**
- Create: `src/trawl/quota.py`
- Test: `tests/test_quota_tracker.py`

- [ ] **Step 1: Write the failing test**

`tests/test_quota_tracker.py`:
```python
from datetime import datetime

from trawl.quota import QuotaTracker


def _tracker(tmp_path, now):
    return QuotaTracker(home=tmp_path / "h", now=lambda: now[0])


def test_record_and_count(tmp_path):
    now = [datetime(2026, 6, 15, 12, 0)]
    t = _tracker(tmp_path, now)
    assert t.count("exa", "month") == 0
    t.record("exa", "month")
    t.record("exa", "month")
    assert t.count("exa", "month") == 2
    assert t.is_over("exa", 2, "month") is True
    assert t.is_over("exa", 3, "month") is False


def test_month_window_resets_on_new_month(tmp_path):
    now = [datetime(2026, 6, 30, 23, 0)]
    t = _tracker(tmp_path, now)
    t.record("exa", "month")
    assert t.count("exa", "month") == 1
    now[0] = datetime(2026, 7, 1, 0, 1)  # new month
    assert t.count("exa", "month") == 0


def test_day_window_resets_on_new_day(tmp_path):
    now = [datetime(2026, 6, 15, 23, 59)]
    t = _tracker(tmp_path, now)
    t.record("serper", "day")
    assert t.count("serper", "day") == 1
    now[0] = datetime(2026, 6, 16, 0, 1)
    assert t.count("serper", "day") == 0


def test_persists_across_instances(tmp_path):
    now = [datetime(2026, 6, 15, 12, 0)]
    QuotaTracker(home=tmp_path / "h", now=lambda: now[0]).record("exa", "month")
    t2 = QuotaTracker(home=tmp_path / "h", now=lambda: now[0])
    assert t2.count("exa", "month") == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_quota_tracker.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.quota'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/quota.py`:
```python
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .local_store import trawl_home


def _period_start(window: str, now: datetime) -> str:
    d = now.date()
    if window == "day":
        return d.isoformat()
    if window == "month":
        return d.replace(day=1).isoformat()
    return "all-time"


class QuotaTracker:
    """Per-provider call counter with windowed reset, persisted locally.
    Offline-safe and zero added hot-path latency (a small local JSON file)."""

    def __init__(self, home: Path | None = None, now=None) -> None:
        self.home = home or trawl_home()
        self.path = self.home / "quota.json"
        self._now = now or datetime.utcnow
        self._data: dict[str, dict] = self._load()

    def _load(self) -> dict:
        if self.path.exists():
            return json.loads(self.path.read_text(encoding="utf-8"))
        return {}

    def _save(self) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")

    def _entry(self, provider: str, window: str) -> dict:
        period = _period_start(window, self._now())
        entry = self._data.get(provider)
        if entry is None or entry.get("period_start") != period:
            entry = {"period_start": period, "count": 0}
            self._data[provider] = entry
        return entry

    def record(self, provider: str, window: str = "month") -> None:
        self._entry(provider, window)["count"] += 1
        self._save()

    def count(self, provider: str, window: str = "month") -> int:
        return self._entry(provider, window)["count"]

    def is_over(self, provider: str, limit: int, window: str = "month") -> bool:
        return self.count(provider, window) >= limit
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_quota_tracker.py -v`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/quota.py tests/test_quota_tracker.py
git commit -m "feat: add QuotaTracker (local windowed per-provider counter)"
```

---

### Task 2: QuotaAwareStrategy

**Files:**
- Create: `src/trawl/routing/quota.py`
- Test: `tests/test_quota_strategy.py`

- [ ] **Step 1: Write the failing test**

`tests/test_quota_strategy.py`:
```python
from datetime import datetime

from trawl.quota import QuotaTracker
from trawl.routing.quota import QuotaAwareStrategy
from trawl.routing.strategy import PriorityStrategy, RoutingStrategy


def _tracker(tmp_path):
    return QuotaTracker(home=tmp_path / "h", now=lambda: datetime(2026, 6, 15, 12, 0))


def test_is_routing_strategy(tmp_path):
    s = QuotaAwareStrategy(PriorityStrategy(["a"]), _tracker(tmp_path), {})
    assert isinstance(s, RoutingStrategy)


def test_demotes_over_quota_to_end_preserving_base_order(tmp_path):
    tracker = _tracker(tmp_path)
    # exa cap is 2/month; push it over
    tracker.record("exa", "month")
    tracker.record("exa", "month")
    base = PriorityStrategy(["exa", "tavily", "firecrawl"])
    caps = {"exa": (2, "month"), "tavily": (1000, "month")}
    s = QuotaAwareStrategy(base, tracker, caps)
    plan = s.plan("search", ["exa", "tavily", "firecrawl"])
    # exa demoted to the end; under-quota providers keep base order
    assert plan == ["tavily", "firecrawl", "exa"]


def test_providers_without_caps_are_never_demoted(tmp_path):
    base = PriorityStrategy(["serper", "exa"])
    s = QuotaAwareStrategy(base, _tracker(tmp_path), {})  # no caps
    assert s.plan("search", ["serper", "exa"]) == ["serper", "exa"]


def test_all_over_quota_still_returns_full_plan(tmp_path):
    tracker = _tracker(tmp_path)
    tracker.record("exa", "month")
    base = PriorityStrategy(["exa"])
    s = QuotaAwareStrategy(base, tracker, {"exa": (1, "month")})
    assert s.plan("search", ["exa"]) == ["exa"]  # demoted but not dropped
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_quota_strategy.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.routing.quota'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/routing/quota.py`:
```python
from __future__ import annotations

from collections.abc import Mapping, Sequence

from ..quota import QuotaTracker
from .strategy import RoutingStrategy


class QuotaAwareStrategy(RoutingStrategy):
    """Wraps a base strategy; demotes providers at/over their quota cap to the
    end of the plan (still tried as a last resort, never hard-dropped)."""

    def __init__(
        self,
        inner: RoutingStrategy,
        tracker: QuotaTracker,
        caps: Mapping[str, tuple[int, str]],  # provider -> (limit, window)
    ) -> None:
        self.inner = inner
        self.tracker = tracker
        self.caps = dict(caps)

    def plan(self, capability: str, available: Sequence[str]) -> list[str]:
        base = self.inner.plan(capability, available)
        under: list[str] = []
        over: list[str] = []
        for provider in base:
            cap = self.caps.get(provider)
            if cap is not None and self.tracker.is_over(provider, cap[0], cap[1]):
                over.append(provider)
            else:
                under.append(provider)
        return under + over
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_quota_strategy.py -v`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/routing/quota.py tests/test_quota_strategy.py
git commit -m "feat: add QuotaAwareStrategy (demote over-quota providers)"
```

---

### Task 3: Quota config + engine wiring

**Files:**
- Modify: `src/trawl/config.py` (`ProviderConfig`)
- Modify: `src/trawl/engine.py`
- Test: `tests/test_engine_quota.py`

- [ ] **Step 1: Write the failing test**

`tests/test_engine_quota.py`:
```python
from datetime import datetime

import pytest

from trawl import engine as engine_mod
from trawl.adapters.base import BaseAdapter, SEARCH
from trawl.engine import Engine
from trawl.models import SearchResponse, SearchResult
from trawl.routing.quota import QuotaAwareStrategy


class _Fake(BaseAdapter):
    def __init__(self, api_key, name):
        self.api_key = api_key
        self.name = name
        self.capabilities = frozenset({SEARCH})

    def search(self, query, *, max_results=5):
        return SearchResponse(query=query, provider=self.name, latency_ms=1,
                              results=[SearchResult(title="t", url="u", provider=self.name)])


def _config(tmp_path, body):
    p = tmp_path / "config.toml"
    p.write_text(body, encoding="utf-8")
    return p


def test_quota_caps_wrap_strategy_and_drain_then_fall_over(tmp_path, monkeypatch):
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "exa", lambda k: _Fake(k, "exa"))
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "tavily", lambda k: _Fake(k, "tavily"))
    monkeypatch.setenv("EXA_KEY", "k")
    monkeypatch.setenv("TAVILY_KEY", "k")
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "home"))
    cfg = _config(
        tmp_path,
        '[providers.exa]\nenabled = true\napi_key_env = "EXA_KEY"\nquota_limit = 1\nquota_window = "month"\n'
        '[providers.tavily]\nenabled = true\napi_key_env = "TAVILY_KEY"\n'
        '[routing]\norder = ["exa", "tavily"]\n',
    )
    eng = Engine.from_config(cfg, emit=None)
    assert isinstance(eng.executor.strategy, QuotaAwareStrategy)

    # First call: exa is under quota → exa serves, and the emit records the call.
    assert eng.search("q1").provider == "exa"
    # exa now at its cap (1) → next call demotes exa, tavily serves.
    assert eng.search("q2").provider == "tavily"


def test_no_caps_means_no_quota_wrapping(tmp_path, monkeypatch):
    from trawl.routing.strategy import PriorityStrategy
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "tavily", lambda k: _Fake(k, "tavily"))
    monkeypatch.setenv("TAVILY_KEY", "k")
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "home"))
    cfg = _config(tmp_path, '[providers.tavily]\nenabled = true\napi_key_env = "TAVILY_KEY"\n')
    eng = Engine.from_config(cfg, emit=None)
    assert isinstance(eng.executor.strategy, PriorityStrategy)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_engine_quota.py -v`
Expected: FAIL — `ProviderConfig` has no `quota_limit`/`quota_window`, and the engine never builds a `QuotaAwareStrategy`.

- [ ] **Step 3: Add quota fields to `ProviderConfig` in `src/trawl/config.py`**

Replace the `ProviderConfig` class with:
```python
class ProviderConfig(BaseModel):
    api_key_env: str
    enabled: bool = True
    quota_limit: int | None = None   # max trawl-issued calls to this provider per window
    quota_window: str = "month"      # "day" | "month"
```

- [ ] **Step 4: Wire quota into `src/trawl/engine.py`**

Add imports near the other routing imports:
```python
from .quota import QuotaTracker
from .routing.quota import QuotaAwareStrategy
```

In `Engine.from_config`, find where the base `strategy` is chosen and the `Executor` is built. (After Slice 1 that is `Executor(adapters, PriorityStrategy(order), emit=emit)`; after Slice 6 it is a `strategy` variable then `Executor(adapters, strategy, emit=emit)`.) **Ensure a `strategy` local holds the base strategy** — if your engine still inlines `PriorityStrategy(order)`, extract it first:
```python
        strategy = PriorityStrategy(order)   # (or the Slice 6 quality selection, unchanged)
```

Then replace the `Executor(...)` construction with quota-wrapping + emit-recording:
```python
        caps = {
            name: (pc.quota_limit, pc.quota_window)
            for name, pc in config.providers.items()
            if pc.enabled and pc.quota_limit is not None and name in adapters
        }
        tracker = QuotaTracker() if caps else None
        if tracker is not None:
            strategy = QuotaAwareStrategy(strategy, tracker, caps)

        def _record_and_emit(event) -> None:
            if tracker is not None and event.provider in caps:
                tracker.record(event.provider, caps[event.provider][1])
            if emit is not None:
                emit(event)

        executor = Executor(adapters, strategy, emit=_record_and_emit)
        return cls(adapters, executor, config)
```

> Note: the executor emits one `UsageEvent` per provider attempt, so each provider call increments its window counter — which is exactly the "trawl-issued calls" cap from [[decisions/0010-quota-routing|ADR-0010]]. The tracker write is a small local-file append, off the network path.

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_engine_quota.py tests/test_engine.py -v`
Expected: PASS — quota draining + fall-over works; the no-caps default path is unchanged.

- [ ] **Step 6: Commit**

```bash
git add src/trawl/config.py src/trawl/engine.py tests/test_engine_quota.py
git commit -m "feat: per-provider quota caps wrap routing and record on emit"
```

---

### Task 4: Control-plane usage ingestion

**Files:**
- Modify: `src/trawl_cloud/models.py` (add `UsageEventRecord`)
- Create: `src/trawl_cloud/routers/usage.py`
- Modify: `src/trawl_cloud/app.py` (include router)
- Test: `tests/cloud/test_usage.py`

- [ ] **Step 1: Write the failing test**

`tests/cloud/test_usage.py`:
```python
def test_ingest_and_summary(client, auth_headers):
    payload = {"events": [
        {"provider": "exa", "capability": "search", "success": True, "latency_ms": 12},
        {"provider": "exa", "capability": "search", "success": False, "latency_ms": 0},
        {"provider": "tavily", "capability": "scrape", "success": True, "latency_ms": 30},
    ]}
    r = client.post("/v1/usage", headers=auth_headers, json=payload)
    assert r.status_code == 200
    assert r.json() == {"ingested": 3}

    s = client.get("/v1/usage/summary", headers=auth_headers)
    assert s.status_code == 200
    by_key = {(row["provider"], row["capability"]): row for row in s.json()}
    assert by_key[("exa", "search")]["calls"] == 2
    assert by_key[("exa", "search")]["successes"] == 1
    assert by_key[("tavily", "scrape")]["calls"] == 1


def test_usage_requires_auth(client):
    assert client.post("/v1/usage", json={"events": []}).status_code == 401
    assert client.get("/v1/usage/summary").status_code == 401
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/cloud/test_usage.py -v`
Expected: FAIL — 404 on `/v1/usage` (router not wired).

- [ ] **Step 3: Write the implementation**

Append to `src/trawl_cloud/models.py`:
```python
from datetime import datetime


class UsageEventRecord(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    provider: str = Field(index=True)
    capability: str
    success: bool = True
    latency_ms: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

`src/trawl_cloud/routers/usage.py`:
```python
from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session, select

from ..db import get_session
from ..models import UsageEventRecord, User
from ..security import get_current_user

router = APIRouter(prefix="/v1/usage", tags=["usage"])


class UsageEventIn(BaseModel):
    provider: str
    capability: str
    success: bool = True
    latency_ms: int = 0
    error: str | None = None


class UsageBatch(BaseModel):
    events: list[UsageEventIn]


@router.post("")
def ingest(
    body: UsageBatch,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    for e in body.events:
        session.add(UsageEventRecord(
            user_id=user.id, provider=e.provider, capability=e.capability,
            success=e.success, latency_ms=e.latency_ms,
        ))
    session.commit()
    return {"ingested": len(body.events)}


@router.get("/summary")
def summary(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    rows = session.exec(
        select(UsageEventRecord).where(UsageEventRecord.user_id == user.id)
    ).all()
    agg: dict[tuple[str, str], dict] = defaultdict(lambda: {"calls": 0, "successes": 0})
    for r in rows:
        key = (r.provider, r.capability)
        agg[key]["calls"] += 1
        agg[key]["successes"] += 1 if r.success else 0
    return [
        {"provider": p, "capability": c, "calls": v["calls"], "successes": v["successes"]}
        for (p, c), v in agg.items()
    ]
```

In `src/trawl_cloud/app.py`, add inside `create_app` (after the sync include):
```python
    from .routers import usage

    app.include_router(usage.router)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/cloud/test_usage.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/models.py src/trawl_cloud/routers/usage.py src/trawl_cloud/app.py tests/cloud/test_usage.py
git commit -m "feat(cloud): add usage ingestion + summary endpoints"
```

---

### Task 5: UsageReporter (client → control plane) + CloudClient.report_usage

**Files:**
- Modify: `src/trawl/cloud_client.py` (add `report_usage`)
- Create: `src/trawl/usage_reporter.py`
- Test: `tests/test_usage_reporter.py`
- Modify: `README.md`

- [ ] **Step 1: Write the failing test**

`tests/test_usage_reporter.py`:
```python
import httpx
import pytest
import respx

from trawl.cloud_client import CloudClient
from trawl.errors import CloudError
from trawl.executor import UsageEvent
from trawl.usage_reporter import UsageReporter


@respx.mock
def test_cloud_client_report_usage_posts_events():
    route = respx.post("https://cp.example/v1/usage").mock(
        return_value=httpx.Response(200, json={"ingested": 1})
    )
    out = CloudClient("https://cp.example", "tok").report_usage(
        [{"provider": "exa", "capability": "search", "success": True, "latency_ms": 5}]
    )
    assert route.called
    assert route.calls.last.request.headers["authorization"] == "Bearer tok"
    assert out == {"ingested": 1}


class _FakeClient:
    def __init__(self):
        self.sent = []

    def report_usage(self, events):
        self.sent.append(list(events))
        return {"ingested": len(events)}


class _FailingClient:
    def report_usage(self, events):
        raise CloudError("offline")


def _event(provider="exa"):
    return UsageEvent(provider=provider, capability="search", success=True, latency_ms=5)


def test_flush_sends_and_clears_buffer():
    client = _FakeClient()
    reporter = UsageReporter(client)
    reporter.record(_event())
    reporter.record(_event("tavily"))
    assert reporter.flush() == 2
    assert client.sent[0][0]["provider"] == "exa"
    assert reporter.flush() == 0  # buffer now empty


def test_flush_keeps_buffer_on_failure():
    reporter = UsageReporter(_FailingClient())
    reporter.record(_event())
    assert reporter.flush() == 0      # offline-tolerant: nothing reported
    # buffer retained, so a later flush against a working client still sends it
    reporter.client = _FakeClient()
    assert reporter.flush() == 1


def test_record_auto_flushes_at_max_buffer():
    client = _FakeClient()
    reporter = UsageReporter(client, max_buffer=2)
    reporter.record(_event())
    reporter.record(_event())  # hits max_buffer → auto-flush
    assert client.sent and len(client.sent[0]) == 2


def test_no_client_is_a_noop():
    reporter = UsageReporter(None)
    reporter.record(_event())
    assert reporter.flush() == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_usage_reporter.py -v`
Expected: FAIL — `CloudClient` has no `report_usage`, and `trawl.usage_reporter` doesn't exist.

- [ ] **Step 3: Write the implementation**

Add to `src/trawl/cloud_client.py` inside the `CloudClient` class:
```python
    def report_usage(self, events: list[dict]) -> dict:
        url = f"{self.base_url}/v1/usage"
        try:
            resp = self._client.post(url, headers=self._headers(), json={"events": events})
        except httpx.RequestError as e:
            raise CloudError(f"control plane unreachable: {e}") from e
        if resp.status_code != 200:
            raise CloudError(f"usage report failed (HTTP {resp.status_code}): {resp.text[:200]}")
        return resp.json()
```

`src/trawl/usage_reporter.py`:
```python
from __future__ import annotations

from .cloud_client import CloudClient
from .errors import CloudError
from .executor import UsageEvent


class UsageReporter:
    """Buffers usage events and flushes them to the control plane. Offline-
    tolerant: on failure the buffer is retained for a later flush. Designed to
    be the engine's `emit` target in production (never blocks a call)."""

    def __init__(self, client: CloudClient | None, *, max_buffer: int = 100) -> None:
        self.client = client
        self.max_buffer = max_buffer
        self.buffer: list[dict] = []

    def record(self, event: UsageEvent) -> None:
        self.buffer.append({
            "provider": event.provider,
            "capability": event.capability,
            "success": event.success,
            "latency_ms": event.latency_ms,
            "error": event.error,
        })
        if len(self.buffer) >= self.max_buffer:
            self.flush()

    def flush(self) -> int:
        if self.client is None or not self.buffer:
            return 0
        try:
            self.client.report_usage(self.buffer)
        except CloudError:
            return 0  # keep the buffer; never lose events or raise on the hot path
        sent = len(self.buffer)
        self.buffer = []
        return sent
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_usage_reporter.py -v`
Expected: PASS (6 passed: 1 client + 5 reporter).

- [ ] **Step 5: Document quota + usage in the README**

In `README.md`, under the config section, add quota fields to the TOML sample:
```toml
[providers.exa]
enabled = true
api_key_env = "EXA_API_KEY"
quota_limit = 1000      # drain up to 1000 free calls/window before falling over
quota_window = "month"  # "day" | "month"
```

And add a short note:
```markdown
### Quota-aware routing (drain free tiers)

Set `quota_limit` / `quota_window` per provider and trawl walks your ordered list,
demoting any provider that's hit its cap for the window and rolling over to the next —
so you exhaust free tiers in your preferred order before paying anyone. Counts are tracked
locally (`~/.trawl/quota.json`) and reported to the dashboard when you're logged in.
```

- [ ] **Step 6: Run the full suite**

Run: `pytest -v`
Expected: PASS — all of Slices 1–6 green.

- [ ] **Step 7: Commit**

```bash
git add src/trawl/cloud_client.py src/trawl/usage_reporter.py tests/test_usage_reporter.py README.md
git commit -m "feat: add UsageReporter + CloudClient.report_usage; docs for quota"
```

---

## Definition of done (Slice 5)

- `pytest -v` fully green.
- Per-provider `quota_limit`/`quota_window` make the engine **drain free tiers in order, then fall over** — proven by the engine test (exa serves until its cap, then tavily takes over).
- `QuotaAwareStrategy` wraps **whatever** base strategy the config selects (Priority or Quality) without modifying it — the strategy interface composes.
- Usage events flow to the control plane via `UsageReporter` → `POST /v1/usage`, offline-tolerant; `GET /v1/usage/summary` aggregates per provider/capability for the dashboard.
- The quota counter is local (zero hot-path network), and the cloud aggregate is read-only this slice — eventual consistency across devices is the accepted trade-off ([[decisions/0005-data-path|ADR-0005]]).

## Self-review notes (author checklist run against the spec)

- **Spec coverage:** quota tracker (local counter + windowed reset) ✓ (Task 1), `QuotaAwareStrategy` ordered + quota-aware ✓ (Task 2), config caps + engine wiring + record-on-emit ✓ (Task 3), usage-event reporting to control plane ✓ (Tasks 4–5). Matches [[decisions/0010-quota-routing|ADR-0010]] and the §1A pricing/metering spine.
- **Placeholder scan:** none — all code/test steps complete.
- **Type consistency:** `QuotaTracker.record/count/is_over(provider, window)`, `QuotaAwareStrategy(inner, tracker, caps: provider->(limit, window))`, the `ProviderConfig` quota fields, `CloudClient.report_usage(events)`, and `UsageReporter.record(UsageEvent)`/`flush()` are consistent across tasks. The reporter reads the Slice 1 `UsageEvent` fields (`provider`/`capability`/`success`/`latency_ms`/`error`) verbatim, and the cloud `UsageEventIn` matches the JSON the reporter posts.
- **Composition with Slice 6:** Task 3 wraps the `strategy` variable regardless of whether it's `PriorityStrategy` or `QualityStrategy`, and includes an explicit instruction to extract the variable if Slice 6 hasn't landed — so the two slices compose in either execution order.
- **Hot-path discipline:** quota recording is a local file append in the `emit` callback (already async-of-the-result in spirit — emit fires after the result is obtained); usage reporting buffers and never raises. The control plane is not consulted to make a routing decision.

---
[[plans/README|Plans index]] · [[plans/0004-slice-4-login-sync|Slice 4]] · [[decisions/0010-quota-routing|ADR-0010]] · [[03-architecture|Architecture]]
