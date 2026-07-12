---
title: "Slice 3 — Control Plane I (auth, keys, sync) Implementation Plan"
tags:
  - type/project
  - status/implemented
  - topic/backend
  - topic/cybersecurity
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-12
---

# Slice 3 — Control Plane I (auth, keys, sync) Implementation Plan

> **Implementation status (2026-07-12):** Complete on `codex/control-plane`, pending merge. The
> implementation uses the current `trawl.providers` registry (Firecrawl, Exa, Crawl4AI), includes
> FastAPI/Uvicorn in the `cloud` extra, persists Crawl4AI `base_url`/`mode`, and provides the
> `trawl-cloud` server command. The checkboxes below preserve the original planning record.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stand up the **cloud control plane**: a FastAPI service where a user registers (gets a trawl token), stores provider API keys **envelope-encrypted at rest**, validates them ("test key"), sets routing order, and pulls everything back via a **sync** endpoint — the data the local engine will consume in Slice 4.

**Architecture:** A separate package `trawl_cloud` (FastAPI + SQLModel/SQLite in dev, Postgres in prod). Provider secrets are encrypted via a `KeyManager` abstraction (local Fernet impl now; real KMS later — see [[decisions/0008-key-custody|ADR-0008]]). Auth is a bearer **trawl token** (random secret; only its SHA-256 hash is stored). The "test key" probe **reuses the open-core `trawl` adapters** to validate a credential against the live provider. The control plane is **not** on the hot path ([[decisions/0005-data-path|ADR-0005]]); it serves config, not searches.

**Tech Stack:** Python 3.11+, FastAPI/Uvicorn (the `cloud` optional dependency group), **SQLModel**
(SQLAlchemy 2 + pydantic), **cryptography** (Fernet), `pytest` + FastAPI `TestClient`. Depends on
the open-core `trawl` package for the test-key probe.

**Prerequisite:** [[plans/0001-slice-1-core-cli-mcp|Slice 1]] and
[[plans/0002-slice-2-providers-http|Slice 2]] implemented (the cloud imports `trawl.providers`).

**Scope note:** Control Plane I only. Out of scope (later slices): `trawl login`/client sync wiring (Slice 4), quota aggregate, signed leases + billing (Slice 7), dashboard UI (Slice 8), OAuth login, real cloud KMS, multi-seat/teams. Per [[decisions/0016-open-core|ADR-0016]] the control plane is the **closed/cloud** component; it lives in `trawl_cloud/` here for development and would move to a private repo before any public open-core release.

---

## File Structure

```
pyproject.toml                       # MODIFY — add [cloud] optional deps (sqlmodel, cryptography)
src/trawl_cloud/
  __init__.py
  crypto.py                          # KeyManager + LocalKeyManager + key_manager_from_env
  db.py                              # make_engine, get_session dependency, init_models
  models.py                          # User, ProviderCredential, RoutingPolicy
  security.py                        # hash_token, get_current_user dependency
  app.py                             # create_app(engine, key_manager) + run_cloud()
  routers/
    __init__.py
    auth.py                          # POST /v1/auth/register, GET /v1/me
    providers.py                     # PUT/GET /v1/providers, POST /v1/providers/{p}/test
    routing.py                       # PUT/GET /v1/routing
    sync.py                          # GET /v1/sync
tests/cloud/
  conftest.py                        # engine/km/client/auth_headers fixtures
  test_crypto.py
  test_models.py
  test_app.py
  test_auth.py
  test_providers.py
  test_test_key.py
  test_routing.py
  test_sync.py
```

---

### Task 1: Cloud deps + envelope encryption

**Files:**
- Modify: `pyproject.toml`
- Create: `src/trawl_cloud/__init__.py`, `src/trawl_cloud/crypto.py`
- Test: `tests/cloud/test_crypto.py`

- [ ] **Step 1: Add the cloud optional-dependency group**

In `pyproject.toml`, add a `cloud` group under `[project.optional-dependencies]` (keep the existing `dev` line):
```toml
[project.optional-dependencies]
dev = ["pytest>=8", "respx>=0.21"]
cloud = ["sqlmodel>=0.0.16", "cryptography>=42"]
```

Run: `pip install -e ".[dev,cloud]"`
Expected: installs sqlmodel + cryptography (fastapi/uvicorn already present from Slice 2).

- [ ] **Step 2: Write the failing test**

`tests/cloud/test_crypto.py`:
```python
import pytest
from cryptography.fernet import Fernet

from trawl_cloud.crypto import LocalKeyManager, key_manager_from_env


def test_roundtrip():
    km = LocalKeyManager(Fernet.generate_key())
    ct = km.encrypt("tvly-secret")
    assert ct != "tvly-secret"
    assert km.decrypt(ct) == "tvly-secret"


def test_ciphertext_is_not_deterministic():
    km = LocalKeyManager(Fernet.generate_key())
    assert km.encrypt("x") != km.encrypt("x")  # Fernet embeds a random IV/timestamp


def test_key_manager_from_env_requires_key(monkeypatch):
    monkeypatch.delenv("TRAWL_CLOUD_MASTER_KEY", raising=False)
    with pytest.raises(RuntimeError):
        key_manager_from_env()


def test_key_manager_from_env_reads_key(monkeypatch):
    key = Fernet.generate_key().decode()
    monkeypatch.setenv("TRAWL_CLOUD_MASTER_KEY", key)
    km = key_manager_from_env()
    assert km.decrypt(km.encrypt("hi")) == "hi"
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/cloud/test_crypto.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl_cloud'`.

- [ ] **Step 4: Write the implementation**

`src/trawl_cloud/__init__.py`:
```python
__version__ = "0.0.1"
```

`src/trawl_cloud/crypto.py`:
```python
from __future__ import annotations

import os
from abc import ABC, abstractmethod

from cryptography.fernet import Fernet


class KeyManager(ABC):
    """Envelope-encryption boundary. LocalKeyManager now; cloud KMS later (ADR-0008)."""

    @abstractmethod
    def encrypt(self, plaintext: str) -> str:
        ...

    @abstractmethod
    def decrypt(self, ciphertext: str) -> str:
        ...


class LocalKeyManager(KeyManager):
    def __init__(self, key: bytes) -> None:
        self._fernet = Fernet(key)

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        return self._fernet.decrypt(ciphertext.encode()).decode()


def key_manager_from_env() -> KeyManager:
    key = os.environ.get("TRAWL_CLOUD_MASTER_KEY")
    if not key:
        raise RuntimeError(
            "TRAWL_CLOUD_MASTER_KEY not set. Generate one with: "
            "python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
        )
    return LocalKeyManager(key.encode())
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/cloud/test_crypto.py -v`
Expected: PASS (4 passed).

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml src/trawl_cloud/__init__.py src/trawl_cloud/crypto.py tests/cloud/test_crypto.py
git commit -m "feat(cloud): add envelope-encryption KeyManager + cloud deps"
```

---

### Task 2: Database models

**Files:**
- Create: `src/trawl_cloud/db.py`, `src/trawl_cloud/models.py`
- Test: `tests/cloud/test_models.py`

- [ ] **Step 1: Write the failing test**

`tests/cloud/test_models.py`:
```python
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select

from trawl_cloud.models import ProviderCredential, RoutingPolicy, User


def _engine():
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SQLModel.metadata.create_all(eng)
    return eng


def test_user_and_credential_persist():
    eng = _engine()
    with Session(eng) as s:
        u = User(email="dev@trawl.dev", token_hash="h")
        s.add(u)
        s.commit()
        s.refresh(u)
        s.add(ProviderCredential(user_id=u.id, provider="tavily", ciphertext="ct", enabled=True))
        s.add(RoutingPolicy(user_id=u.id, order_json='["tavily"]'))
        s.commit()
    with Session(eng) as s:
        cred = s.exec(select(ProviderCredential).where(ProviderCredential.provider == "tavily")).one()
        assert cred.ciphertext == "ct"
        policy = s.exec(select(RoutingPolicy)).one()
        assert policy.order_json == '["tavily"]'
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/cloud/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl_cloud.models'`.

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/models.py`:
```python
from __future__ import annotations

from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    token_hash: str = Field(index=True)


class ProviderCredential(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    provider: str = Field(index=True)
    ciphertext: str
    enabled: bool = True


class RoutingPolicy(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, unique=True)
    order_json: str = "[]"
```

`src/trawl_cloud/db.py`:
```python
from __future__ import annotations

from fastapi import Request
from sqlmodel import Session, SQLModel, create_engine


def make_engine(url: str):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args)


def init_models(engine) -> None:
    from . import models  # noqa: F401  (import to register tables)

    SQLModel.metadata.create_all(engine)


def get_session(request: Request):
    with Session(request.app.state.engine) as session:
        yield session
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/cloud/test_models.py -v`
Expected: PASS (1 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/db.py src/trawl_cloud/models.py tests/cloud/test_models.py
git commit -m "feat(cloud): add User/ProviderCredential/RoutingPolicy models + db helpers"
```

---

### Task 3: App factory + health + test fixtures

**Files:**
- Create: `src/trawl_cloud/app.py`, `src/trawl_cloud/routers/__init__.py`
- Create: `tests/cloud/conftest.py`, `tests/cloud/test_app.py`

- [ ] **Step 1: Write the failing test + fixtures**

`tests/cloud/conftest.py`:
```python
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import create_engine

from trawl_cloud.app import create_app
from trawl_cloud.crypto import LocalKeyManager


@pytest.fixture
def engine():
    return create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )


@pytest.fixture
def km():
    return LocalKeyManager(Fernet.generate_key())


@pytest.fixture
def client(engine, km):
    return TestClient(create_app(engine, km))
```

`tests/cloud/test_app.py`:
```python
def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/cloud/test_app.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl_cloud.app'`.

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/routers/__init__.py`:
```python
# Router package.
```

`src/trawl_cloud/app.py`:
```python
from __future__ import annotations

from fastapi import FastAPI

from .db import init_models


def create_app(engine, key_manager) -> FastAPI:
    app = FastAPI(title="trawl control plane", version="0.0.1")
    app.state.engine = engine
    app.state.km = key_manager
    init_models(engine)

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    return app


def run_cloud(host: str = "127.0.0.1", port: int = 8000) -> None:
    import os

    import uvicorn

    from .crypto import key_manager_from_env
    from .db import make_engine

    engine = make_engine(os.environ.get("TRAWL_CLOUD_DB", "sqlite:///./trawl_cloud.db"))
    uvicorn.run(create_app(engine, key_manager_from_env()), host=host, port=port)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/cloud/test_app.py -v`
Expected: PASS (1 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/app.py src/trawl_cloud/routers/__init__.py tests/cloud/conftest.py tests/cloud/test_app.py
git commit -m "feat(cloud): add app factory, health check, and test fixtures"
```

---

### Task 4: Auth — register + bearer token

**Files:**
- Create: `src/trawl_cloud/security.py`, `src/trawl_cloud/routers/auth.py`
- Modify: `src/trawl_cloud/app.py` (include auth router)
- Modify: `tests/cloud/conftest.py` (add `auth_headers`)
- Test: `tests/cloud/test_auth.py`

- [ ] **Step 1: Write the failing test + extend fixtures**

Append to `tests/cloud/conftest.py`:
```python
@pytest.fixture
def auth_headers(client):
    r = client.post("/v1/auth/register", json={"email": "dev@trawl.dev"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}
```

`tests/cloud/test_auth.py`:
```python
def test_register_returns_token(client):
    r = client.post("/v1/auth/register", json={"email": "a@trawl.dev"})
    assert r.status_code == 200
    assert r.json()["token"]


def test_register_duplicate_email_rejected(client):
    client.post("/v1/auth/register", json={"email": "a@trawl.dev"})
    r = client.post("/v1/auth/register", json={"email": "a@trawl.dev"})
    assert r.status_code == 409


def test_me_requires_valid_token(client, auth_headers):
    assert client.get("/v1/me").status_code == 401
    assert client.get("/v1/me", headers={"Authorization": "Bearer nope"}).status_code == 401
    r = client.get("/v1/me", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["email"] == "dev@trawl.dev"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/cloud/test_auth.py -v`
Expected: FAIL — 404 on `/v1/auth/register` (router not wired).

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/security.py`:
```python
from __future__ import annotations

import hashlib

from fastapi import Depends, Header, HTTPException
from sqlmodel import Session, select

from .db import get_session
from .models import User


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def get_current_user(
    authorization: str = Header(default=""),
    session: Session = Depends(get_session),
) -> User:
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="missing bearer token")
    user = session.exec(select(User).where(User.token_hash == hash_token(token))).first()
    if user is None:
        raise HTTPException(status_code=401, detail="invalid token")
    return user
```

`src/trawl_cloud/routers/auth.py`:
```python
from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlmodel import Session, select

from ..db import get_session
from ..models import User
from ..security import get_current_user, hash_token

router = APIRouter(prefix="/v1", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr


@router.post("/auth/register")
def register(req: RegisterRequest, session: Session = Depends(get_session)):
    exists = session.exec(select(User).where(User.email == req.email)).first()
    if exists is not None:
        raise HTTPException(status_code=409, detail="email already registered")
    token = secrets.token_urlsafe(32)
    user = User(email=req.email, token_hash=hash_token(token))
    session.add(user)
    session.commit()
    return {"email": req.email, "token": token}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email}
```

In `src/trawl_cloud/app.py`, wire the router — add the import and `include_router` inside `create_app` (right after `init_models(engine)`):
```python
    from .routers import auth

    app.include_router(auth.router)
```

> Note: `EmailStr` requires `email-validator`. Add it to the `cloud` deps in `pyproject.toml`:
> `cloud = ["sqlmodel>=0.0.16", "cryptography>=42", "email-validator>=2"]` then re-run `pip install -e ".[dev,cloud]"`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/cloud/test_auth.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/security.py src/trawl_cloud/routers/auth.py src/trawl_cloud/app.py tests/cloud/conftest.py tests/cloud/test_auth.py pyproject.toml
git commit -m "feat(cloud): add register + bearer-token auth"
```

---

### Task 5: Provider credential endpoints (encrypted store + masked list)

**Files:**
- Create: `src/trawl_cloud/routers/providers.py`
- Modify: `src/trawl_cloud/app.py` (include providers router)
- Test: `tests/cloud/test_providers.py`

- [ ] **Step 1: Write the failing test**

`tests/cloud/test_providers.py`:
```python
def test_put_and_list_provider(client, auth_headers):
    r = client.put(
        "/v1/providers/tavily",
        headers=auth_headers,
        json={"api_key": "tvly-supersecret", "enabled": True},
    )
    assert r.status_code == 200
    assert r.json()["provider"] == "tavily"
    assert r.json()["masked"].endswith("cret")
    assert "supersecret" not in r.json()["masked"]

    lst = client.get("/v1/providers", headers=auth_headers)
    assert lst.status_code == 200
    items = lst.json()
    assert len(items) == 1
    assert items[0]["provider"] == "tavily"
    assert items[0]["enabled"] is True
    assert "api_key" not in items[0]  # never returns plaintext in the list


def test_put_is_upsert(client, auth_headers):
    client.put("/v1/providers/tavily", headers=auth_headers, json={"api_key": "k1", "enabled": True})
    client.put("/v1/providers/tavily", headers=auth_headers, json={"api_key": "k2", "enabled": False})
    items = client.get("/v1/providers", headers=auth_headers).json()
    assert len(items) == 1
    assert items[0]["enabled"] is False


def test_requires_auth(client):
    assert client.get("/v1/providers").status_code == 401
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/cloud/test_providers.py -v`
Expected: FAIL — 404 on `/v1/providers` (router not wired).

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/routers/providers.py`:
```python
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlmodel import Session, select

from ..db import get_session
from ..models import ProviderCredential, User
from ..security import get_current_user

router = APIRouter(prefix="/v1/providers", tags=["providers"])


class ProviderUpsert(BaseModel):
    api_key: str
    enabled: bool = True


def _mask(api_key: str) -> str:
    return ("•" * 4 + api_key[-4:]) if len(api_key) >= 4 else "••••"


@router.put("/{provider}")
def upsert_provider(
    provider: str,
    body: ProviderUpsert,
    request: Request,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    km = request.app.state.km
    cred = session.exec(
        select(ProviderCredential).where(
            ProviderCredential.user_id == user.id, ProviderCredential.provider == provider
        )
    ).first()
    if cred is None:
        cred = ProviderCredential(user_id=user.id, provider=provider)
    cred.ciphertext = km.encrypt(body.api_key)
    cred.enabled = body.enabled
    session.add(cred)
    session.commit()
    return {"provider": provider, "enabled": body.enabled, "masked": _mask(body.api_key)}


@router.get("")
def list_providers(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    creds = session.exec(
        select(ProviderCredential).where(ProviderCredential.user_id == user.id)
    ).all()
    return [{"provider": c.provider, "enabled": c.enabled} for c in creds]
```

In `src/trawl_cloud/app.py`, add inside `create_app` (after the auth include):
```python
    from .routers import providers

    app.include_router(providers.router)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/cloud/test_providers.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/routers/providers.py src/trawl_cloud/app.py tests/cloud/test_providers.py
git commit -m "feat(cloud): encrypted provider credential upsert + masked list"
```

---

### Task 6: "Test key" probe (reuses open-core adapters)

**Files:**
- Modify: `src/trawl_cloud/routers/providers.py` (add test endpoint)
- Test: `tests/cloud/test_test_key.py`

- [ ] **Step 1: Write the failing test**

`tests/cloud/test_test_key.py`:
```python
import pytest

from trawl.adapters.base import BaseAdapter, SEARCH
from trawl.errors import ProviderError
from trawl.models import SearchResponse, SearchResult


class _GoodAdapter(BaseAdapter):
    name = "good"
    capabilities = frozenset({SEARCH})

    def __init__(self, api_key):
        self.api_key = api_key

    def search(self, query, *, max_results=5):
        return SearchResponse(
            query=query, provider="good", latency_ms=1,
            results=[SearchResult(title="t", url="u", provider="good")],
        )


class _BadAdapter(_GoodAdapter):
    name = "bad"

    def search(self, query, *, max_results=5):
        raise ProviderError("bad", "invalid key", status_code=401)


@pytest.fixture
def patch_registry(monkeypatch):
    import trawl_cloud.routers.providers as prov
    monkeypatch.setitem(prov.ADAPTER_REGISTRY, "good", _GoodAdapter)
    monkeypatch.setitem(prov.ADAPTER_REGISTRY, "bad", _BadAdapter)


def test_test_key_ok(client, auth_headers, patch_registry):
    client.put("/v1/providers/good", headers=auth_headers, json={"api_key": "k"})
    r = client.post("/v1/providers/good/test", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_test_key_failure_reports_reason(client, auth_headers, patch_registry):
    client.put("/v1/providers/bad", headers=auth_headers, json={"api_key": "k"})
    r = client.post("/v1/providers/bad/test", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["ok"] is False
    assert "invalid key" in r.json()["detail"]


def test_test_key_unknown_provider(client, auth_headers):
    client.put("/v1/providers/nosuch", headers=auth_headers, json={"api_key": "k"})
    r = client.post("/v1/providers/nosuch/test", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["ok"] is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/cloud/test_test_key.py -v`
Expected: FAIL — 404 on `/v1/providers/{p}/test`.

- [ ] **Step 3: Write the implementation**

At the top of `src/trawl_cloud/routers/providers.py`, add imports:
```python
from trawl.adapters import ADAPTER_REGISTRY
from trawl.errors import ProviderError
from fastapi import HTTPException
```

Then add this endpoint to the same router:
```python
@router.post("/{provider}/test")
def test_key(
    provider: str,
    request: Request,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    km = request.app.state.km
    cred = session.exec(
        select(ProviderCredential).where(
            ProviderCredential.user_id == user.id, ProviderCredential.provider == provider
        )
    ).first()
    if cred is None:
        raise HTTPException(status_code=404, detail="provider not configured")
    adapter_cls = ADAPTER_REGISTRY.get(provider)
    if adapter_cls is None:
        return {"provider": provider, "ok": False, "detail": "no adapter registered for provider"}
    adapter = adapter_cls(km.decrypt(cred.ciphertext))
    try:
        adapter.search("trawl key validation", max_results=1)
    except ProviderError as e:
        return {"provider": provider, "ok": False, "detail": str(e)}
    return {"provider": provider, "ok": True, "detail": "ok"}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/cloud/test_test_key.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/routers/providers.py tests/cloud/test_test_key.py
git commit -m "feat(cloud): test-key probe reusing open-core adapters"
```

---

### Task 7: Routing policy endpoints

**Files:**
- Create: `src/trawl_cloud/routers/routing.py`
- Modify: `src/trawl_cloud/app.py` (include routing router)
- Test: `tests/cloud/test_routing.py`

- [ ] **Step 1: Write the failing test**

`tests/cloud/test_routing.py`:
```python
def test_routing_defaults_empty(client, auth_headers):
    r = client.get("/v1/routing", headers=auth_headers)
    assert r.status_code == 200
    assert r.json() == {"order": []}


def test_set_and_get_routing(client, auth_headers):
    r = client.put("/v1/routing", headers=auth_headers, json={"order": ["exa", "tavily"]})
    assert r.status_code == 200
    assert client.get("/v1/routing", headers=auth_headers).json() == {"order": ["exa", "tavily"]}


def test_routing_upsert(client, auth_headers):
    client.put("/v1/routing", headers=auth_headers, json={"order": ["a"]})
    client.put("/v1/routing", headers=auth_headers, json={"order": ["b", "c"]})
    assert client.get("/v1/routing", headers=auth_headers).json() == {"order": ["b", "c"]}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/cloud/test_routing.py -v`
Expected: FAIL — 404 on `/v1/routing`.

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/routers/routing.py`:
```python
from __future__ import annotations

import json

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session, select

from ..db import get_session
from ..models import RoutingPolicy, User
from ..security import get_current_user

router = APIRouter(prefix="/v1/routing", tags=["routing"])


class RoutingBody(BaseModel):
    order: list[str]


@router.get("")
def get_routing(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    policy = session.exec(select(RoutingPolicy).where(RoutingPolicy.user_id == user.id)).first()
    return {"order": json.loads(policy.order_json) if policy else []}


@router.put("")
def set_routing(
    body: RoutingBody,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    policy = session.exec(select(RoutingPolicy).where(RoutingPolicy.user_id == user.id)).first()
    if policy is None:
        policy = RoutingPolicy(user_id=user.id)
    policy.order_json = json.dumps(body.order)
    session.add(policy)
    session.commit()
    return {"order": body.order}
```

In `src/trawl_cloud/app.py`, add inside `create_app` (after providers include):
```python
    from .routers import routing

    app.include_router(routing.router)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/cloud/test_routing.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl_cloud/routers/routing.py src/trawl_cloud/app.py tests/cloud/test_routing.py
git commit -m "feat(cloud): routing policy get/set endpoints"
```

---

### Task 8: Sync endpoint + end-to-end

**Files:**
- Create: `src/trawl_cloud/routers/sync.py`
- Modify: `src/trawl_cloud/app.py` (include sync router)
- Test: `tests/cloud/test_sync.py`

- [ ] **Step 1: Write the failing test**

`tests/cloud/test_sync.py`:
```python
def test_sync_returns_decrypted_config_end_to_end(client, auth_headers):
    # 1. add two providers (one disabled), 2. set routing, 3. sync
    client.put("/v1/providers/tavily", headers=auth_headers, json={"api_key": "tvly-1", "enabled": True})
    client.put("/v1/providers/exa", headers=auth_headers, json={"api_key": "exa-2", "enabled": False})
    client.put("/v1/routing", headers=auth_headers, json={"order": ["tavily", "exa"]})

    r = client.get("/v1/sync", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["routing"] == {"order": ["tavily", "exa"]}

    by_provider = {p["provider"]: p for p in body["providers"]}
    assert by_provider["tavily"]["api_key"] == "tvly-1"   # decrypted for the client
    assert by_provider["tavily"]["enabled"] is True
    assert by_provider["exa"]["api_key"] == "exa-2"
    assert by_provider["exa"]["enabled"] is False


def test_sync_requires_auth(client):
    assert client.get("/v1/sync").status_code == 401
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/cloud/test_sync.py -v`
Expected: FAIL — 404 on `/v1/sync`.

- [ ] **Step 3: Write the implementation**

`src/trawl_cloud/routers/sync.py`:
```python
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Request
from sqlmodel import Session, select

from ..db import get_session
from ..models import ProviderCredential, RoutingPolicy, User
from ..security import get_current_user

router = APIRouter(prefix="/v1", tags=["sync"])


@router.get("/sync")
def sync(
    request: Request,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    km = request.app.state.km
    creds = session.exec(
        select(ProviderCredential).where(ProviderCredential.user_id == user.id)
    ).all()
    policy = session.exec(select(RoutingPolicy).where(RoutingPolicy.user_id == user.id)).first()
    return {
        "providers": [
            {"provider": c.provider, "enabled": c.enabled, "api_key": km.decrypt(c.ciphertext)}
            for c in creds
        ],
        "routing": {"order": json.loads(policy.order_json) if policy else []},
    }
```

In `src/trawl_cloud/app.py`, add inside `create_app` (after routing include):
```python
    from .routers import sync

    app.include_router(sync.router)
```

- [ ] **Step 4: Run the full cloud suite**

Run: `pytest tests/cloud -v`
Expected: PASS — all Slice 3 cloud tests green.

- [ ] **Step 5: Run the entire repo suite (cloud must not break core)**

Run: `pytest -v`
Expected: PASS — Slice 1 + Slice 2 + Slice 3.

- [ ] **Step 6: Commit**

```bash
git add src/trawl_cloud/routers/sync.py src/trawl_cloud/app.py tests/cloud/test_sync.py
git commit -m "feat(cloud): sync endpoint returning decrypted config; full e2e"
```

---

## Definition of done (Slice 3)

- `pytest -v` green across core (Slices 1–2) and cloud (Slice 3).
- A user can: register → receive a trawl token → store provider keys (encrypted at rest) → list them masked → validate a key via "test key" → set routing order → `GET /v1/sync` returns the decrypted config the local engine will consume.
- Provider plaintext keys are returned **only** by the authenticated `/v1/sync` (and never in the list endpoint); at rest they are Fernet-encrypted.
- The "test key" probe reuses the **open-core adapters** — one source of truth for provider behavior.

## Self-review notes (author checklist run against the spec)

- **Spec coverage:** auth + trawl-token ✓ (Task 4); config/key service envelope-encrypted ✓ (Tasks 1, 5); "test key" ✓ (Task 6); routing storage ✓ (Task 7); **sync** ✓ (Task 8). Matches the control-plane items in [[03-architecture]] §"Control plane" and [[04-v1-scope]].
- **Placeholder scan:** none — all code/test steps complete.
- **Type consistency:** `KeyManager.encrypt/decrypt`, `create_app(engine, key_manager)`, `get_session`/`get_current_user` dependencies, `hash_token`, and the `User`/`ProviderCredential`/`RoutingPolicy` fields are consistent across tasks. Endpoint shapes (`/v1/providers`, `/v1/routing`, `/v1/sync`) are stable and consumed by Slice 4.
- **Security notes (intentional, per [[decisions/0008-key-custody|ADR-0008]]):** Slice 3 uses a single Fernet master key behind the `KeyManager` abstraction; **true per-record DEK envelope + cloud KMS, key rotation, audit logging, and rate limiting are later hardening**. Tokens are stored as SHA-256 hashes (not plaintext). Sync returns plaintext keys over what must be TLS in production.
- **Open-core boundary:** `trawl_cloud` is the closed/cloud component ([[decisions/0016-open-core|ADR-0016]]); it depends on the open `trawl` package, not vice versa.

---
[[plans/README|Plans index]] · [[plans/0002-slice-2-providers-http|Slice 2]] · [[03-architecture|Architecture]] · [[decisions/0008-key-custody|ADR-0008]]
