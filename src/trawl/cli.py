from __future__ import annotations

import json
import shutil
from pathlib import Path

import typer

from trawl.bench import Workload, render_markdown, run_benchmark
from trawl.config import default_config_path, load_config
from trawl.engine import Engine

app = typer.Typer(no_args_is_help=True)


def _engine(config_path: Path | None = None) -> Engine:
    engine = Engine.from_config(load_config(config_path))
    for name, reason in engine.skipped.items():
        typer.echo(f"warning: skipping provider '{name}': {reason}", err=True)
    return engine


@app.command()
def init(force: bool = False):
    target = default_config_path()
    if target.exists() and not force:
        raise typer.BadParameter(f"{target} already exists; pass --force to overwrite")
    source = Path(__file__).resolve().parents[2] / "examples" / "trawl.toml"
    if source.exists():
        shutil.copyfile(source, target)
    else:
        target.write_text("[providers]\n\n[routing]\nsearch = []\nscrape = []\n", encoding="utf-8")
    typer.echo(f"created {target}")


@app.command()
def search(query: str, max_results: int = 5, provider: str | None = None):
    response = _engine().search(query, max_results=max_results, provider=provider)
    typer.echo(response.model_dump_json(indent=2))


@app.command()
def scrape(url: str, provider: str | None = None):
    document = _engine().scrape(url, provider=provider)
    typer.echo(document.model_dump_json(indent=2))


@app.command()
def crawl(url: str, max_pages: int = 10, provider: str | None = None):
    result = _engine().crawl(url, max_pages=max_pages, provider=provider)
    typer.echo(result.model_dump_json(indent=2))


@app.command()
def providers():
    engine = _engine()
    rows = []
    for name, provider in engine.config.providers.items():
        if name in engine.adapters:
            status = "active"
        elif not provider.enabled:
            status = "disabled"
        elif name in engine.skipped:
            status = "skipped"
        else:
            status = "unregistered"
        rows.append({"provider": name, "status": status, "api_key_env": provider.api_key_env})
    typer.echo(json.dumps(rows, indent=2))


@app.command()
def bench(workload_file: Path, out: Path = Path("benchmark-report.md")):
    engine = _engine()
    workload = Workload.load(workload_file)
    result = run_benchmark(workload, engine.adapters)
    out.write_text(render_markdown(result), encoding="utf-8")
    typer.echo(f"wrote {out}")


@app.command()
def mcp():
    from trawl.mcp_server import run_stdio

    run_stdio()


def main():
    app()
