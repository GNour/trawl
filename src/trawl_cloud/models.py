from __future__ import annotations

from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    token_hash: str = Field(index=True)


class ProviderCredential(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    provider: str = Field(index=True)
    ciphertext: str
    enabled: bool = True
    base_url: str | None = None
    mode: str = "crawl"


class RoutingPolicy(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True, unique=True)
    order_json: str = "[]"
