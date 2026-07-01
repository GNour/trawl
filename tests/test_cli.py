from typer.testing import CliRunner

from trawl.cli import app


def test_cli_providers_runs_without_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(app, ["init"])

    assert result.exit_code == 0
    assert (tmp_path / "trawl.toml").exists()
