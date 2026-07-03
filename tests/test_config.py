import pytest

from trawl.config import ProviderConfig, load_config, resolve_api_key
from trawl.errors import ConfigError


def test_load_config_from_toml(tmp_path):
    path = tmp_path / "trawl.toml"
    path.write_text(
        """
[providers.firecrawl]
enabled = true
api_key_env = "FIRECRAWL_API_KEY"

[routing]
search = ["firecrawl"]
scrape = ["firecrawl"]
""".strip(),
        encoding="utf-8",
    )

    config = load_config(path)

    assert config.providers["firecrawl"].enabled is True
    assert config.routing.search == ["firecrawl"]


def test_resolve_api_key_reads_env(monkeypatch):
    monkeypatch.setenv("EXA_API_KEY", "exa-key")
    provider = ProviderConfig(enabled=True, api_key_env="EXA_API_KEY")

    assert resolve_api_key("exa", provider) == "exa-key"


def test_resolve_api_key_missing_env_raises_without_secret():
    provider = ProviderConfig(enabled=True, api_key_env="MISSING_KEY")

    with pytest.raises(ConfigError) as err:
        resolve_api_key("exa", provider)

    assert "MISSING_KEY" in str(err.value)


def test_provider_config_allows_missing_api_key_env():
    provider = ProviderConfig(enabled=True, base_url="http://localhost:11235")
    assert provider.api_key_env is None


def test_resolve_api_key_returns_none_when_not_configured():
    provider = ProviderConfig(enabled=True)
    assert resolve_api_key("crawl4ai", provider) is None
