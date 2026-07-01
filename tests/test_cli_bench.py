from typer.testing import CliRunner

from trawl.cli import app


def test_bench_command_writes_report(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "trawl.toml").write_text("", encoding="utf-8")
    workload = tmp_path / "workload.json"
    workload.write_text('{"items":[]}', encoding="utf-8")
    out = tmp_path / "report.md"

    result = CliRunner().invoke(app, ["bench", str(workload), "--out", str(out)])

    assert result.exit_code == 0
    assert out.exists()
    assert "# trawl Benchmark Report" in out.read_text(encoding="utf-8")
