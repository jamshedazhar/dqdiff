import importlib.util
import shutil
import uuid
from pathlib import Path
from typing import Annotated

import duckdb
import typer

from dqdiff import __version__
from dqdiff.config.loader import load_mapping
from dqdiff.connectors.catalog import connector_rows
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.dialects.registry import DialectRegistry
from dqdiff.engine.compare import DuckDiffEngine
from dqdiff.engine.orchestrator import Orchestrator, RunReport
from dqdiff.report.summary import format_summary
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.paths import staging_root
from dqdiff.security.secrets import SecretResolver
from dqdiff.state.store import StateStore

app = typer.Typer(add_completion=False, no_args_is_help=True)
connectors_app = typer.Typer(no_args_is_help=True)
app.add_typer(connectors_app, name="connectors")


def _show_version(value: bool) -> None:
    if value:
        typer.echo(f"dqdiff {__version__}")
        raise typer.Exit()


@app.callback()
def root(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_show_version,
            is_eager=True,
            help="Show version.",
        ),
    ] = False,
) -> None:
    pass


def _exit_code(report: RunReport) -> int:
    if report.status == "clean":
        return 0
    if report.status == "mismatch":
        return 1
    return 2


def _installed_extensions() -> set[str]:
    connection = duckdb.connect()
    try:
        rows = connection.execute(
            "SELECT extension_name FROM duckdb_extensions() WHERE installed"
        ).fetchall()
        return {row[0] for row in rows}
    finally:
        connection.close()


def _has_module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


@connectors_app.command("list")
def connectors_list() -> None:
    for name, dialect, status, hint in connector_rows(_installed_extensions(), _has_module):
        typer.echo(f"{name}\t{dialect}\t{status}\t{hint}".rstrip())


@app.command("dry-run")
def dry_run(mapping: Annotated[Path, typer.Option("--mapping")]) -> None:
    config = load_mapping(mapping)
    for table in config.tables:
        typer.echo(
            f"{table.name}: {table.source.connection} -> "
            f"{table.destination.connection} [{table.effective_mode}]"
        )


@app.command("run")
def run(
    mapping: Annotated[Path, typer.Option("--mapping")],
    state: Annotated[Path, typer.Option("--state")] = Path(".dqdiff-state.duckdb"),
    run_id: Annotated[str | None, typer.Option("--run-id")] = None,
    resume: Annotated[bool, typer.Option("--resume")] = False,
) -> None:
    config = load_mapping(mapping)
    store = StateStore(state)
    session = DuckDBSession(config.runtime)
    try:
        connectors = ConnectorRegistry()
        connectors.load_entry_points()
        dialects = DialectRegistry()
        dialects.load_entry_points()
        secrets = SecretResolver().resolve_all(config)
        orchestrator = Orchestrator(
            config,
            store,
            connectors,
            dialects,
            session,
            DuckDiffEngine(session),
            secrets=secrets,
        )
        report = orchestrator.run(run_id or uuid.uuid4().hex[:12], resume=resume)
        typer.echo(format_summary(report))
        raise typer.Exit(code=_exit_code(report))
    finally:
        session.close()
        store.close()


@app.command("cleanup")
def cleanup(
    state: Annotated[Path, typer.Option("--state")],
    run_id: Annotated[str, typer.Option("--run-id")],
    temp_dir: Annotated[Path, typer.Option("--temp-dir")] = Path(".dqdiff-tmp"),
) -> None:
    del state
    root = staging_root(temp_dir, run_id)
    if root.exists():
        shutil.rmtree(root)
    typer.echo(f"cleaned run {run_id}")


def main() -> None:
    app()
