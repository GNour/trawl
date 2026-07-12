from __future__ import annotations

import os

import uvicorn
from fastapi import FastAPI

from .crypto import key_manager_from_env
from .db import init_models, make_engine


def create_app(engine, key_manager) -> FastAPI:
    app = FastAPI(title="trawl control plane", version="0.0.1")
    app.state.engine = engine
    app.state.key_manager = key_manager
    init_models(engine)

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    return app


def run_cloud(host: str = "127.0.0.1", port: int = 8000) -> None:
    engine = make_engine(os.environ.get("TRAWL_CLOUD_DB", "sqlite:///./trawl_cloud.db"))
    uvicorn.run(create_app(engine, key_manager_from_env()), host=host, port=port)
