from __future__ import annotations

import os
import tomllib
from pathlib import Path

from pydantic import BaseModel, Field

from trawl.errors import ConfigError


def default_config_path() -> Path:
    return Path.cwd() / "trawl.toml"


class ProviderConfig(BaseModel):
    enabled: bool = True
    api_key_env: str | None = None
    base_url: str | None = None
    mode: str = "crawl"


class RoutingConfig(BaseModel):
    search: list[str] = Field(default_factory=list)
    scrape: list[str] = Field(default_factory=list)
    crawl: list[str] = Field(default_factory=list)


class TrawlConfig(BaseModel):
    providers: dict[str, ProviderConfig] = Field(default_factory=dict)
    routing: RoutingConfig = Field(default_factory=RoutingConfig)


def load_config(path: Path | str | None = None) -> TrawlConfig:
    config_path = Path(path) if path is not None else default_config_path()
    if not config_path.exists():
        raise ConfigError(f"config file not found: {config_path}")
    data = tomllib.loads(config_path.read_text(encoding="utf-8"))
    return TrawlConfig.model_validate(data)


def resolve_api_key(provider_name: str, provider: ProviderConfig) -> str | None:
    if provider.api_key_env is None:
        return None
    value = os.environ.get(provider.api_key_env)
    if not value:
        raise ConfigError(f"{provider_name} requires environment variable {provider.api_key_env}")
    return value
