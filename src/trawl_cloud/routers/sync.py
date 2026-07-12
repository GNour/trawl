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
    credentials = session.exec(
        select(ProviderCredential)
        .where(ProviderCredential.user_id == user.id)
        .order_by(ProviderCredential.provider)
    ).all()
    policy = session.exec(select(RoutingPolicy).where(RoutingPolicy.user_id == user.id)).first()
    return {
        "providers": [
            {
                "provider": credential.provider,
                "api_key": request.app.state.key_manager.decrypt(credential.ciphertext),
                "enabled": credential.enabled,
                "base_url": credential.base_url,
                "mode": credential.mode,
            }
            for credential in credentials
        ],
        "routing": {"order": json.loads(policy.order_json) if policy else []},
    }
