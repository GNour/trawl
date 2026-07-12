from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlmodel import Session, select

from trawl.errors import ProviderError
from trawl.providers import ADAPTER_REGISTRY
from trawl.providers.base import SCRAPE, SEARCH

from ..db import get_session
from ..models import ProviderCredential, User
from ..security import get_current_user

router = APIRouter(prefix="/v1/providers", tags=["providers"])


class ProviderUpsert(BaseModel):
    api_key: str
    enabled: bool = True
    base_url: str | None = None
    mode: str = "crawl"


def _mask(api_key: str) -> str:
    return f"••••{api_key[-4:]}" if len(api_key) >= 4 else "••••"


def _credential_for(provider: str, session: Session, user: User) -> ProviderCredential | None:
    return session.exec(
        select(ProviderCredential).where(
            ProviderCredential.user_id == user.id,
            ProviderCredential.provider == provider,
        )
    ).first()


@router.put("/{provider}")
def upsert_provider(
    provider: str,
    body: ProviderUpsert,
    request: Request,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    credential = _credential_for(provider, session, user)
    if credential is None:
        credential = ProviderCredential(user_id=user.id, provider=provider, ciphertext="")
    credential.ciphertext = request.app.state.key_manager.encrypt(body.api_key)
    credential.enabled = body.enabled
    credential.base_url = body.base_url
    credential.mode = body.mode
    session.add(credential)
    session.commit()
    return {"provider": provider, "enabled": body.enabled, "masked": _mask(body.api_key)}


@router.get("")
def list_providers(session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    credentials = session.exec(
        select(ProviderCredential)
        .where(ProviderCredential.user_id == user.id)
        .order_by(ProviderCredential.provider)
    ).all()
    return [
        {
            "provider": credential.provider,
            "enabled": credential.enabled,
            "base_url": credential.base_url,
            "mode": credential.mode,
        }
        for credential in credentials
    ]


@router.post("/{provider}/test")
def test_key(
    provider: str,
    request: Request,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    credential = _credential_for(provider, session, user)
    if credential is None:
        raise HTTPException(status_code=404, detail="provider not configured")
    adapter_class = ADAPTER_REGISTRY.get(provider)
    if adapter_class is None:
        return {"provider": provider, "ok": False, "detail": "no adapter registered for provider"}

    adapter_kwargs = {
        "api_key": request.app.state.key_manager.decrypt(credential.ciphertext),
        "base_url": credential.base_url,
    }
    if provider == "crawl4ai":
        adapter_kwargs["mode"] = credential.mode
    adapter = adapter_class(**adapter_kwargs)
    try:
        if adapter.supports(SEARCH):
            adapter.search("trawl key validation", max_results=1)
        elif adapter.supports(SCRAPE):
            adapter.scrape("https://example.com")
        else:
            return {"provider": provider, "ok": False, "detail": "no supported validation method"}
    except ProviderError as error:
        return {"provider": provider, "ok": False, "detail": error.safe_message}
    except Exception:
        return {"provider": provider, "ok": False, "detail": "provider validation failed"}
    return {"provider": provider, "ok": True, "detail": "ok"}
