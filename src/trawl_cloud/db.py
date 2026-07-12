from __future__ import annotations

from collections.abc import Generator
from importlib import import_module

from fastapi import Request
from sqlmodel import Session, SQLModel, create_engine


def make_engine(url: str):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args)


def init_models(engine) -> None:
    import_module(".models", package=__package__)
    SQLModel.metadata.create_all(engine)


def get_session(request: Request) -> Generator[Session, None, None]:
    with Session(request.app.state.engine) as session:
        yield session
