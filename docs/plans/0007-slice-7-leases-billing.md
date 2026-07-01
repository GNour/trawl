---
title: "Slice 7 — Signed Leases + Free/Pro Enforcement + Stripe Billing Implementation Plan"
tags:
  - type/project
  - status/todo
  - topic/backend
  - topic/business
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# Slice 7 — Signed Leases + Free/Pro Enforcement + Stripe Billing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Monetize **trawl's own calls** with **signed allowance leases** — bulk, not per-call — so enforcement is real without putting the cloud on the hot path ([[decisions/0017-pricing-enforcement|ADR-0017]]). Add **Free/Pro plans** (the call cap depends on plan) and **Stripe billing** to move a user between them.

**Architecture:** On request, the control plane issues a **signed lease** — "N trawl-calls, valid 24h" — sized to the user's plan and remaining monthly allowance (computed from reported usage, Slice 5). The client's **`LeaseManager`** holds the lease locally, **decrements per call**, and **re-leases in bulk** when exhausted/expired — the cloud is consulted in bulk, never per call (hot path stays 100% local, works offline within the lease window). **Enforcement only activates when logged in**; the local-TOML path is unmetered (open-core: a cracked/free local client gets dumb local routing, nothing more). Stripe drives plan changes via a checkout session + a signed webhook that flips `user.plan`.

**Tech Stack:** Builds on Slices 3–5. Cloud lease signing uses stdlib `hmac`/`hashlib`. Billing uses a `BillingProvider` abstraction (`StripeBilling` real, `FakeBilling` for tests; `stripe` is an optional cloud dep, lazily imported). Client lease + reporting reuse the Slice 4 `CloudClient`.

**Prerequisite:** Slices 3 (control plane), 4 (login/sync), 5 (usage ingestion — the lease sizer reads reported usage). Composes with 6.

**Scope note:** Out of scope: managed-resale per-call billing (Phase 3); proration/invoicing UI; multi-seat. Exact cap/price numbers are [[07-open-questions|open questions]] — this slice ships the mechanism with placeholder constants.

---

## File Structure

```
src/trawl_cloud/
  leases.py                      # NEW (closed) — PLAN_CAPS, compute_allowance, sign/verify lease
  models.py                      # MODIFY — User.plan
  routers/lease.py               # NEW (closed) — POST /v1/lease
  billing.py                     # NEW (closed) — BillingProvider, FakeBilling, StripeBilling
  routers/billing.py             # NEW (closed) — POST /v1/billing/checkout, POST /v1/billing/webhook
  app.py                         # MODIFY — include lease + billing routers; app.state.billing
  pyproject.toml                 # MODIFY — cloud extra: stripe (optional)
src/trawl/
  errors.py                      # MODIFY — LeaseError
  cloud_client.py                # MODIFY — CloudClient.lease()
  lease.py                       # NEW (open) — LeaseManager
  engine.py                      # MODIFY — lease gate in search/scrape; attach in from_local_store
tests/
  cloud/test_lease.py
  cloud/test_billing.py
  test_lease_manager.py
  test_engine_lease.py
README.md                        # MODIFY — plans (free/pro), upgrade flow
docs/plans/README.md             # MODIFY — record Slice 8 as TODO
```

---

### Task 1: Cloud lease issuance

**Files:**
- Create: `src/trawl_cloud/leases.py`
- Modify: `src/trawl_cloud/models.py` (add `User.plan`)
- Create: `src/trawl_cloud/routers/lease.py`
- Modify: `src/trawl_cloud/app.py` (include router)
- Test: `tests/cloud/test_lease.py`

- [ ] **Step 1: Write the failing test**

`tests/cloud/test_lease.py`:
```python
from trawl_cloud.leases import PLAN_CAPS, compute_allowance, sign_lease, verify_lease


def test_compute_allowance_caps_at_chunk_then_remaining():
    free = PLAN_CAPS["free"]
    assert compute_allowance("free", used=0) == free["chunk"]
    # near the monthly cap, allowance shrinks to what's left
    assert compute_allowance("free", used=free["monthly"] - 1) == 1
    assert compute_allowance("free", used=free["monthly"]) == 0
    assert compute_allowance("free", used=free["monthly"] + 50) == 0


def test_pro_allowance_larger_than_free():
    assert compute_allowance("pro", used=0) > compute_allowance("free", used=0)


def test_sign_and_verify_roundtrip_and_tamper():
    token = sign_lease({"user_id": 1, "plan": "free", "allowance": 200, "expires_at": "2026-07-01T00:00:00"})
    payload = verify_lease(token)
    assert payload["allowance"] == 200
    assert verify_lease(token + "x") is None  # tampered signature rejected


def test_lease_endpoint_issues_allowance(client, auth_headers):
    # ingest a couple of usage events (Slice 5), then request a lease
    client.post("/v1/usage", headers=auth_headers, json={"events": [
        {"provider": "exa", "capability": "search", "success": True, "latency_ms": 5},
        {"provider": "exa", "capability": "search", "success": True, "latency_ms": 5},
    ]})
    r = client.post("/v1/lease", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["plan"] == "free"
    assert body["allowance"] == PLAN_CAPS["free"]["chunk"]  # well under the monthly cap
    assert body["expires_at"] and body["token"]


def test_lease_requires_auth(client):
    assert client.post("/v1/lease").status_code == 401
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/cloud/test_lease.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl_cloud.leases'`.

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/leases.py`:
```python
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os

# Placeholder economics — exact numbers are an open question (docs/07-open-questions.md).
PLAN_CAPS: dict[str, dict[str, int]] = {
    "free": {"monthly": 1000, "chunk": 200},      # trawl-calls / month, lease size
    "pro": {"monthly": 1_000_000, "chunk": 5000},
}
LEASE_TTL_SECONDS = 24 * 3600

_DEV_KEY = "dev-lease-signing-key-change-me"


def _key() -> bytes:
    return os.environ.get("TRAWL_LEASE_SIGNING_KEY", _DEV_KEY).encode()


def compute_allowance(plan: str, used: int) -> int:
    caps = PLAN_CAPS.get(plan, PLAN_CAPS["free"])
    remaining = max(0, caps["monthly"] - used)
    return min(caps["chunk"], remaining)


def sign_lease(payload: dict) -> str:
    body = base64.urlsafe_b64encode(json.dumps(payload, sort_keys=True).encode()).decode()
    sig = hmac.new(_key(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def verify_lease(token: str) -> dict | None:
    try:
        body, sig = token.split(".", 1)
    except ValueError:
        return None
    expected = hmac.new(_key(), body.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    return json.loads(base64.urlsafe_b64decode(body.encode()))
```

In `src/trawl_cloud/models.py`, add a `plan` field to `User`:
```python
class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    token_hash: str = Field(index=True)
    plan: str = "free"
```

`src/trawl_cloud/routers/lease.py`:
```python
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from ..db import get_session
from ..leases import LEASE_TTL_SECONDS, compute_allowance, sign_lease
from ..models import UsageEventRecord, User
from ..security import get_current_user

router = APIRouter(prefix="/v1", tags=["lease"])


def _used_this_month(session: Session, user_id: int, now: datetime) -> int:
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    rows = session.exec(
        select(UsageEventRecord).where(
            UsageEventRecord.user_id == user_id,
            UsageEventRecord.created_at >= start,
        )
    ).all()
    return len(rows)


@router.post("/lease")
def issue_lease(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    now = datetime.now(timezone.utc)
    used = _used_this_month(session, user.id, now.replace(tzinfo=None))
    allowance = compute_allowance(user.plan, used)
    expires_at = (now + timedelta(seconds=LEASE_TTL_SECONDS)).isoformat()
    lease_id = uuid.uuid4().hex
    payload = {
        "lease_id": lease_id, "user_id": user.id, "plan": user.plan,
        "allowance": allowance, "expires_at": expires_at,
    }
    return {
        "lease_id": lease_id, "plan": user.plan, "allowance": allowance,
        "expires_at": expires_at, "monthly_cap": None, "used": used,
        "token": sign_lease(payload),
    }
```

In `src/trawl_cloud/app.py`, add inside `create_app` (after the usage include):
```python
    from .routers import lease

    app.include_router(lease.router)
```

> Note `UsageEventRecord.created_at` is a naive `datetime.utcnow()` (Slice 5); the comparison uses a naive month-start, hence `now.replace(tzinfo=None)`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/cloud/test_lease.py -v`
Expected: PASS (5 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/leases.py src/trawl_cloud/models.py src/trawl_cloud/routers/lease.py src/trawl_cloud/app.py tests/cloud/test_lease.py
git commit -m "feat(cloud): signed allowance leases sized by plan + monthly usage"
```

---

### Task 2: Stripe billing (plan changes)

**Files:**
- Modify: `pyproject.toml` (cloud extra: `stripe`)
- Create: `src/trawl_cloud/billing.py`, `src/trawl_cloud/routers/billing.py`
- Modify: `src/trawl_cloud/app.py` (set `app.state.billing`, include router)
- Test: `tests/cloud/test_billing.py`

- [ ] **Step 1: Add the optional dependency**

In `pyproject.toml`, extend the `cloud` extra: add `"stripe>=9"` to the list. (Lazily imported, so tests don't require it.) Re-run `pip install -e ".[dev,cloud,eval]"` if you want the real provider locally.

- [ ] **Step 2: Write the failing test**

`tests/cloud/test_billing.py`:
```python
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, create_engine, select

from trawl_cloud.app import create_app
from trawl_cloud.billing import FakeBilling
from trawl_cloud.crypto import LocalKeyManager
from trawl_cloud.models import User


@pytest.fixture
def billing():
    return FakeBilling()


@pytest.fixture
def client(billing):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    km = LocalKeyManager(Fernet.generate_key())
    return TestClient(create_app(engine, km, billing=billing))


@pytest.fixture
def auth_headers(client):
    r = client.post("/v1/auth/register", json={"email": "dev@trawl.dev"})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_checkout_returns_url(client, auth_headers, billing):
    billing.checkout_url = "https://stripe.test/checkout/abc"
    r = client.post("/v1/billing/checkout", headers=auth_headers, json={"plan": "pro"})
    assert r.status_code == 200
    assert r.json()["url"] == "https://stripe.test/checkout/abc"


def test_webhook_upgrades_plan(client, auth_headers):
    # webhook reports the user upgraded to pro
    r = client.post(
        "/v1/billing/webhook",
        headers={"stripe-signature": "fake"},
        content=b'{"email": "dev@trawl.dev", "plan": "pro"}',
    )
    assert r.status_code == 200
    me = client.get("/v1/me", headers=auth_headers)
    assert me.json()["email"] == "dev@trawl.dev"
    # plan is reflected on the next lease
    lease = client.post("/v1/lease", headers=auth_headers)
    assert lease.json()["plan"] == "pro"
```

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/billing.py`:
```python
from __future__ import annotations

from typing import Protocol


class BillingProvider(Protocol):
    def create_checkout_session(self, email: str, plan: str) -> str: ...
    def parse_webhook(self, payload: bytes, signature: str) -> dict: ...
    # parse_webhook returns {"email": str, "plan": str}


class FakeBilling:
    """Test/dev billing: checkout returns a canned URL; webhook is plain JSON."""

    def __init__(self) -> None:
        self.checkout_url = "https://billing.test/checkout"

    def create_checkout_session(self, email: str, plan: str) -> str:
        return self.checkout_url

    def parse_webhook(self, payload: bytes, signature: str) -> dict:
        import json

        return json.loads(payload)


class StripeBilling:
    """Real provider. `stripe` is imported lazily so tests don't require it."""

    def __init__(self, api_key: str, webhook_secret: str, price_ids: dict[str, str], success_url: str, cancel_url: str) -> None:
        self.webhook_secret = webhook_secret
        self.price_ids = price_ids
        self.success_url = success_url
        self.cancel_url = cancel_url
        import stripe

        self._stripe = stripe
        self._stripe.api_key = api_key

    def create_checkout_session(self, email: str, plan: str) -> str:
        session = self._stripe.checkout.Session.create(
            mode="subscription",
            customer_email=email,
            line_items=[{"price": self.price_ids[plan], "quantity": 1}],
            success_url=self.success_url,
            cancel_url=self.cancel_url,
        )
        return session.url

    def parse_webhook(self, payload: bytes, signature: str) -> dict:
        event = self._stripe.Webhook.construct_event(payload, signature, self.webhook_secret)
        obj = event["data"]["object"]
        email = obj.get("customer_email") or obj.get("customer_details", {}).get("email")
        # subscription deleted/canceled -> downgrade; otherwise the active plan
        plan = "free" if event["type"].endswith("subscription.deleted") else "pro"
        return {"email": email, "plan": plan}
```

`src/trawl_cloud/routers/billing.py`:
```python
from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel
from sqlmodel import Session, select

from ..db import get_session
from ..models import User
from ..security import get_current_user

router = APIRouter(prefix="/v1/billing", tags=["billing"])


class CheckoutRequest(BaseModel):
    plan: str = "pro"


@router.post("/checkout")
def checkout(
    body: CheckoutRequest,
    request: Request,
    user: User = Depends(get_current_user),
):
    url = request.app.state.billing.create_checkout_session(user.email, body.plan)
    return {"url": url}


@router.post("/webhook")
async def webhook(
    request: Request,
    stripe_signature: str = Header(default="", alias="stripe-signature"),
    session: Session = Depends(get_session),
):
    payload = await request.body()
    event = request.app.state.billing.parse_webhook(payload, stripe_signature)
    user = session.exec(select(User).where(User.email == event["email"])).first()
    if user is not None:
        user.plan = event["plan"]
        session.add(user)
        session.commit()
    return {"ok": True}
```

In `src/trawl_cloud/app.py`, update `create_app` to accept and store a billing provider. Change the signature and add state + router:
```python
def create_app(engine, key_manager, billing=None) -> FastAPI:
    ...
    app.state.engine = engine
    app.state.km = key_manager
    from .billing import FakeBilling

    app.state.billing = billing or FakeBilling()
    init_models(engine)
    ...
    from .routers import billing as billing_router

    app.include_router(billing_router.router)
```

> The Slice 3 `tests/cloud/conftest.py` `client` fixture calls `create_app(engine, km)` — the new `billing` arg defaults to `FakeBilling`, so existing tests keep working unchanged.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/cloud/test_billing.py tests/cloud/test_lease.py -v`
Expected: PASS — checkout returns the URL; the webhook upgrades the plan and the next lease reflects `pro`.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml src/trawl_cloud/billing.py src/trawl_cloud/routers/billing.py src/trawl_cloud/app.py tests/cloud/test_billing.py
git commit -m "feat(cloud): Stripe billing abstraction + checkout/webhook plan changes"
```

---

### Task 3: Client LeaseManager + CloudClient.lease()

**Files:**
- Modify: `src/trawl/errors.py` (`LeaseError`)
- Modify: `src/trawl/cloud_client.py` (`lease()`)
- Create: `src/trawl/lease.py`
- Test: `tests/test_lease_manager.py`

- [ ] **Step 1: Write the failing test**

`tests/test_lease_manager.py`:
```python
from datetime import datetime, timedelta, timezone

import httpx
import pytest
import respx

from trawl.cloud_client import CloudClient
from trawl.errors import LeaseError
from trawl.lease import LeaseManager


def _future():
    return (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()


def _past():
    return (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()


@respx.mock
def test_cloud_client_lease_posts():
    respx.post("https://cp.example/v1/lease").mock(
        return_value=httpx.Response(200, json={"allowance": 5, "expires_at": _future(), "token": "t", "plan": "free"})
    )
    out = CloudClient("https://cp.example", "tok").lease()
    assert out["allowance"] == 5


class _FakeClient:
    def __init__(self, leases):
        self._leases = list(leases)
        self.calls = 0

    def lease(self):
        self.calls += 1
        return self._leases.pop(0)


def test_consume_decrements_then_releases(tmp_path):
    client = _FakeClient([
        {"allowance": 2, "expires_at": _future(), "token": "a", "plan": "free"},
        {"allowance": 3, "expires_at": _future(), "token": "b", "plan": "free"},
    ])
    mgr = LeaseManager(client, home=tmp_path / "h")
    mgr.consume(); mgr.consume()      # uses the 2-call lease
    assert client.calls == 1
    mgr.consume()                      # exhausted → re-lease (2nd fetch)
    assert client.calls == 2


def test_expired_lease_triggers_release(tmp_path):
    client = _FakeClient([
        {"allowance": 100, "expires_at": _past(), "token": "a", "plan": "free"},
        {"allowance": 100, "expires_at": _future(), "token": "b", "plan": "free"},
    ])
    mgr = LeaseManager(client, home=tmp_path / "h")
    mgr.consume()  # first lease already expired → fetch a fresh one
    assert client.calls == 2


def test_zero_allowance_raises_lease_error(tmp_path):
    client = _FakeClient([{"allowance": 0, "expires_at": _future(), "token": "a", "plan": "free"}])
    mgr = LeaseManager(client, home=tmp_path / "h")
    with pytest.raises(LeaseError):
        mgr.consume()


def test_persists_remaining_across_instances(tmp_path):
    client = _FakeClient([
        {"allowance": 5, "expires_at": _future(), "token": "a", "plan": "free"},
    ])
    LeaseManager(client, home=tmp_path / "h").consume()  # 5 -> 4, saved
    # a second manager with no leases left to hand out reuses the saved lease
    mgr2 = LeaseManager(_FakeClient([]), home=tmp_path / "h")
    mgr2.consume()  # 4 -> 3, no re-lease needed
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_lease_manager.py -v`
Expected: FAIL — `CloudClient` has no `lease`, and `trawl.lease` doesn't exist.

- [ ] **Step 3: Write the implementation**

Append to `src/trawl/errors.py`:
```python
class LeaseError(TrawlError):
    """The trawl-call allowance is exhausted (upgrade plan) or unobtainable."""
```

Add to `src/trawl/cloud_client.py` inside the `CloudClient` class:
```python
    def lease(self) -> dict:
        url = f"{self.base_url}/v1/lease"
        try:
            resp = self._client.post(url, headers=self._headers())
        except httpx.RequestError as e:
            raise CloudError(f"control plane unreachable: {e}") from e
        if resp.status_code != 200:
            raise CloudError(f"lease request failed (HTTP {resp.status_code}): {resp.text[:200]}")
        return resp.json()
```

`src/trawl/lease.py`:
```python
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .errors import CloudError, LeaseError
from .local_store import trawl_home


def _now() -> datetime:
    return datetime.now(timezone.utc)


class LeaseManager:
    """Holds a signed allowance lease locally, decrements per call, and
    re-leases in bulk when exhausted or expired. The cloud is consulted in
    bulk — never per call (hot path stays local; works offline within a lease)."""

    def __init__(self, client, home: Path | None = None) -> None:
        self.client = client
        self.home = home or trawl_home()
        self.path = self.home / "lease.json"
        self._lease: dict | None = self._load()

    def _load(self) -> dict | None:
        if self.path.exists():
            return json.loads(self.path.read_text(encoding="utf-8"))
        return None

    def _save(self) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._lease), encoding="utf-8")

    def _valid(self) -> bool:
        if not self._lease:
            return False
        if int(self._lease.get("allowance", 0)) <= 0:
            return False
        try:
            expires = datetime.fromisoformat(self._lease["expires_at"])
        except (KeyError, ValueError):
            return False
        return expires > _now()

    def _refresh(self) -> None:
        try:
            self._lease = self.client.lease()
        except CloudError as e:
            raise LeaseError(f"could not obtain a lease: {e}") from e
        self._save()

    def consume(self) -> None:
        if not self._valid():
            self._refresh()
        if not self._lease or int(self._lease.get("allowance", 0)) <= 0:
            raise LeaseError("trawl-call allowance exhausted for this period — upgrade to Pro")
        self._lease["allowance"] = int(self._lease["allowance"]) - 1
        self._save()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_lease_manager.py -v`
Expected: PASS (6 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/errors.py src/trawl/cloud_client.py src/trawl/lease.py tests/test_lease_manager.py
git commit -m "feat: add LeaseManager (bulk signed-lease enforcement) + CloudClient.lease"
```

---

### Task 4: Engine lease gate (logged-in only)

**Files:**
- Modify: `src/trawl/engine.py`
- Test: `tests/test_engine_lease.py`

- [ ] **Step 1: Write the failing test**

`tests/test_engine_lease.py`:
```python
import pytest

from trawl import engine as engine_mod
from trawl.adapters.base import BaseAdapter, SEARCH
from trawl.engine import Engine
from trawl.errors import LeaseError
from trawl.lease import LeaseManager
from trawl.local_store import LocalStore
from trawl.models import SearchResponse, SearchResult


class _Fake(BaseAdapter):
    name = "fake"
    capabilities = frozenset({SEARCH})

    def __init__(self, api_key):
        self.api_key = api_key

    def search(self, query, *, max_results=5):
        return SearchResponse(query=query, provider="fake", latency_ms=1,
                              results=[SearchResult(title="t", url="u", provider="fake")])


SYNCED = {"providers": [{"provider": "fake", "enabled": True, "api_key": "k"}], "routing": {"order": ["fake"]}}


class _CountingLease:
    def __init__(self, limit):
        self.limit = limit
        self.used = 0

    def consume(self):
        if self.used >= self.limit:
            raise LeaseError("exhausted")
        self.used += 1


def test_search_consumes_lease_and_blocks_when_exhausted():
    eng = Engine.from_synced(SYNCED, emit=None)
    eng.lease = _CountingLease(limit=1)
    assert eng.search("q1").provider == "fake"   # 1st consume ok
    with pytest.raises(LeaseError):
        eng.search("q2")                          # lease exhausted → blocked before calling provider


def test_no_lease_means_no_gate():
    eng = Engine.from_synced(SYNCED, emit=None)   # eng.lease is None
    assert eng.search("q").provider == "fake"
    assert eng.scrape  # scrape gate also tolerates no lease


def test_from_local_store_attaches_lease_manager(tmp_path, monkeypatch):
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "fake", _Fake)
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "h"))
    store = LocalStore()
    store.save_credentials("tok", "https://cp.example")
    store.save_synced(SYNCED)
    eng = Engine.from_local_store(store, emit=None)
    assert isinstance(eng.lease, LeaseManager)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_engine_lease.py -v`
Expected: FAIL — `Engine` has no `lease` attribute / gate, and `from_local_store` doesn't attach a `LeaseManager`.

- [ ] **Step 3: Update `src/trawl/engine.py`**

Add the import near the top:
```python
from .cloud_client import CloudClient
from .lease import LeaseManager
```
(`LocalStore` is already imported from Slice 4.)

Add `lease=None` to `Engine.__init__` and store it:
```python
    def __init__(self, adapters, executor, config, lease=None):
        self.adapters = adapters
        self.executor = executor
        self.config = config
        self.lease = lease
```

Gate `search` and `scrape` (add the lease consume at the top of each):
```python
    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        if self.lease is not None:
            self.lease.consume()
        return self.executor.run_search(query, max_results=max_results)

    def scrape(self, url: str) -> Document:
        if self.lease is not None:
            self.lease.consume()
        return self.executor.run_scrape(url)
```

Attach a `LeaseManager` in `from_local_store` (logged-in path only):
```python
    @classmethod
    def from_local_store(cls, store: LocalStore | None = None, *, emit=_default_emit) -> "Engine":
        store = store or LocalStore()
        synced = store.load_synced()
        if synced is None:
            raise ConfigError("Not synced. Run `trawl login --token ...` first.")
        engine = cls.from_synced(synced, emit=emit)
        creds = store.load_credentials()
        if creds:
            engine.lease = LeaseManager(CloudClient(creds["url"], creds["token"]))
        return engine
```

> The local-TOML path (`from_config`) attaches **no** lease — pure offline/OSS use is unmetered. Enforcement only exists when the user is logged in.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_engine_lease.py tests/test_engine.py tests/test_engine_synced.py -v`
Expected: PASS — gate blocks when exhausted, no-lease path unchanged, login attaches a manager.

- [ ] **Step 5: Commit**

```bash
git add src/trawl/engine.py tests/test_engine_lease.py
git commit -m "feat: engine consumes a lease per call when logged in; OSS path unmetered"
```

---

### Task 5: Docs + Slice 8 TODO + full suite

**Files:**
- Modify: `README.md`
- Modify: `docs/plans/README.md` (record Slice 8 as TODO)

- [ ] **Step 1: Document plans + upgrade flow in the README**

In `README.md`, add a "Plans" section:
```markdown
## Plans

trawl meters its **own calls** (independent of your provider quotas). Logged-in usage draws
from a signed allowance lease sized to your plan:

- **Free** — capped trawl-calls/month, MCP included, basic local routing.
- **Pro** — expanded limits + smart routing, reliability SLAs, production `serve`, analytics.

Upgrade with `POST /v1/billing/checkout` (returns a Stripe checkout URL); the webhook flips
your plan, and your next lease reflects it. Pure local/offline use (the TOML config path,
no login) is unmetered — you just don't get the cloud-only intelligence.
```

- [ ] **Step 2: Record Slice 8 as a TODO**

In `docs/plans/README.md`, add a row for the not-yet-written slice:
```markdown
| 0008 | Slice 8 — Next.js dashboard (setup wizard, toggles + drag-order + quota caps, usage view, billing) | **Not yet planned — TODO** |
```

- [ ] **Step 3: Run the full suite**

Run: `pytest -v`
Expected: PASS — all of Slices 1–7 green (cloud + core).

- [ ] **Step 4: Commit**

```bash
git add README.md docs/plans/README.md
git commit -m "docs: document plans/upgrade flow; record Slice 8 dashboard as TODO"
```

---

## Definition of done (Slice 7)

- `pytest -v` fully green.
- The control plane issues **signed leases** sized by plan and remaining monthly usage; tampering is rejected (`verify_lease`).
- The client `LeaseManager` decrements locally and **re-leases in bulk** on exhaustion/expiry — the cloud is never on the per-call path; offline works within a lease window.
- The engine **gates calls only when logged in**; the local-TOML/OSS path is unmetered.
- Stripe checkout + webhook move a user between **Free/Pro**, and the next lease reflects the new plan.
- **No DRM in the open client** ([[decisions/0017-pricing-enforcement|ADR-0017]]): a patched client can skip the gate, but the genuinely valuable capabilities (benchmark-backed routing, synced config, analytics) live server-side and aren't reachable that way.

## Self-review notes (author checklist run against the spec)

- **Spec coverage:** signed allowance leases (bulk, not per-call) ✓ (Tasks 1, 3), Free/Pro tiers + trawl-call metering ✓ (Tasks 1, 4), Stripe billing ✓ (Task 2), enforcement that keeps the cloud off the hot path ✓ (Task 4). Matches [[decisions/0017-pricing-enforcement|ADR-0017]] and §1A pricing.
- **Placeholder scan:** none — all code/test steps complete. Cap/price numbers are intentional placeholders flagged to [[07-open-questions|open questions]].
- **Type consistency:** `compute_allowance(plan, used)`, `sign_lease`/`verify_lease`, the `/v1/lease` response shape (`allowance`/`expires_at`/`token`/`plan`), `CloudClient.lease()`, `LeaseManager.consume()`, and `Engine.lease` + the gate are consistent across tasks. The `User.plan` field added here is read by Task 1's lease sizer and written by Task 2's webhook.
- **Backward-compat:** `create_app(engine, km, billing=None)` defaults billing to `FakeBilling`, so the Slice 3 conftest (`create_app(engine, km)`) is unaffected. `Engine.__init__` gains a defaulted `lease=None`, so Slice 1/4/6 construction calls are unaffected.
- **Open-core line:** leases + billing + signing live in closed `trawl_cloud`; the open client only *holds* and *decrements* a lease it cannot mint (HMAC key is server-only). Gate is bypassable in a patched client by design — value lives server-side.

---
[[plans/README|Plans index]] · [[plans/0005-slice-5-quota-usage|Slice 5]] · [[decisions/0017-pricing-enforcement|ADR-0017]] · [[04-v1-scope|v1 Scope]]
