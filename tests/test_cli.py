from typer.testing import CliRunner

from trawl.cli import app


def test_cli_providers_runs_without_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(app, ["init"])

    assert result.exit_code == 0
    assert (tmp_path / "trawl.toml").exists()

    providers = CliRunner().invoke(app, ["providers"])

    assert providers.exit_code == 0
    assert '"provider": "crawl4ai"' in providers.output
    assert '"status": "disabled"' in providers.output


def test_cli_warns_and_reports_status_for_provider_with_missing_key(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("MISSING_KEY", raising=False)
    (tmp_path / "trawl.toml").write_text(
        '[providers.firecrawl]\nenabled = true\napi_key_env = "MISSING_KEY"\n',
        encoding="utf-8",
    )

    result = CliRunner().invoke(app, ["providers"])

    assert result.exit_code == 0
    assert "warning" in result.output.lower()
    assert "MISSING_KEY" in result.output
    assert '"status": "skipped"' in result.output
