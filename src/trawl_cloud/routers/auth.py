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
def register(body: RegisterRequest, session: Session = Depends(get_session)):
    existing = session.exec(select(User).where(User.email == str(body.email))).first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="email already registered")
    token = secrets.token_urlsafe(32)
    user = User(email=str(body.email), token_hash=hash_token(token))
    session.add(user)
    session.commit()
    return {"email": user.email, "token": token}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email}
