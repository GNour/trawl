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
def get_routing(session: Session = Depends(get_session), user: User = Depends(get_current_user)):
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
