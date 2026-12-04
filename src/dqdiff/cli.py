import importlib.util
import shutil
import uuid
from pathlib import Path
from typing import Annotated

import duckdb
import typer

from dqdiff import __version__
from dqdiff.config.loader import load_mapping
from dqdiff.config.models import CONNECTOR_TYPES
from dqdiff.connectors.catalog import CONNECTORS, connector_rows
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.dialects.registry import DialectRegistry
from dqdiff.engine.compare import DuckDiffEngine
from dqdiff.engine.orchestrator import Orchestrator, RunReport
from dqdiff.errors import DqdiffError
from dqdiff.queries.generator import QueryGenerator
from dqdiff.report.json import format_json
from dqdiff.report.summary import format_summary
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.paths import safe_run_id, staging_root
from dqdiff.security.redact import redact_sql, redact_text
from dqdiff.security.secrets import SecretResolver
from dqdiff.state.store import StateStore

app = typer.Typer(add_completion=False, no_args_is_help=True)
connectors_app = typer.Typer(no_args_is_help=True)
app.add_typer(connectors_app, name="connectors")

DIALECT_BY_CONNECTOR = {spec.name: spec.dialect for spec in CONNECTORS}
DIALECT_BY_CONNECTOR["fake"] = "duckdb"
CONNECTOR_ALIASES = {"dlf_paimon": "paimon"}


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


def _fail(exc: Exception, secrets: dict[str, dict[str, str]] | None = None) -> None:
    typer.secho(f"error: {redact_text(str(exc), secrets or {})}", err=True)
    raise typer.Exit(3)


def _installed_extensions() -> set[str]:
    connection = duckdb.connect()
    try:
        rows = connection.execute("SELECT extension_name FROM duckdb_extensions() WHERE installed").fetchall()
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


def _dialect_for(connection_type: str, dialects: DialectRegistry):
    name = CONNECTOR_ALIASES.get(connection_type, connection_type)
    return dialects.get(DIALECT_BY_CONNECTOR.get(name, "duckdb"))


def _relation_with_filter(generator: QueryGenerator, ref, dialect) -> str:
    sql = generator.relation_sql(ref, dialect)
    return f"{sql} WHERE {ref.where}" if ref.where else sql


def _sensitive_options(config) -> dict[str, dict[str, object]]:
    markers = ("password", "secret", "token", "access_key", "api_key")
    return {
        name: {
            key: value for key, value in connection.options.items() if any(marker in key.lower() for marker in markers)
        }
        for name, connection in config.connections.items()
    }


@app.command("dry-run")
def dry_run(mapping: Annotated[Path, typer.Option("--mapping")]) -> None:
    try:
        connectors = ConnectorRegistry()
        connectors.load_entry_points()
        config = load_mapping(
            mapping,
            known_connector_types=set(CONNECTOR_TYPES) | connectors.registered_types(),
        )
        dialects = DialectRegistry()
        dialects.load_entry_points()
        dialects.register("duckdb", DuckDBDialect)
        generator = QueryGenerator()
        for table in config.tables:
            typer.echo(
                f"{table.name}: {table.source.connection} -> {table.destination.connection} [{table.effective_mode}]"
            )
            for label, ref, connection in (
                ("source", table.source, table.source.connection),
                ("destination", table.destination, table.destination.connection),
            ):
                dialect = _dialect_for(config.connections[connection].type, dialects)
                sql = _relation_with_filter(generator, ref, dialect)
                typer.echo(f"  {label}: {redact_sql(sql, _sensitive_options(config))}")
    except typer.Exit:
        raise
    except (DqdiffError, ValueError, KeyError, OSError, TypeError, AttributeError) as exc:
        _fail(exc)


@app.command("run")
def run(
    mapping: Annotated[Path, typer.Option("--mapping")],
    state: Annotated[Path, typer.Option("--state")] = Path(".dqdiff-state.duckdb"),
    run_id: Annotated[str | None, typer.Option("--run-id")] = None,
    resume: Annotated[bool, typer.Option("--resume")] = False,
    report: Annotated[Path | None, typer.Option("--report")] = None,
    log_queries: Annotated[bool, typer.Option("--log-queries", help="Log each connector query with timing.")] = False,
) -> None:
    if resume and run_id is None:
        _fail(ValueError("--resume requires --run-id"))
    store = None
    session = None
    secrets: dict[str, dict[str, str]] = {}
    try:
        resolved_run_id = safe_run_id(run_id or uuid.uuid4().hex[:12])
        connectors = ConnectorRegistry()
        connectors.load_entry_points()
        config = load_mapping(
            mapping,
            known_connector_types=set(CONNECTOR_TYPES) | connectors.registered_types(),
        )
        store = StateStore(state)
        session = DuckDBSession(config.runtime)
        dialects = DialectRegistry()
        dialects.load_entry_points()
        secrets = SecretResolver().resolve_all(config.connections)
        orchestrator = Orchestrator(
            config,
            store,
            connectors,
            dialects,
            session,
            DuckDiffEngine(session),
            secrets=secrets,
            log_queries=log_queries,
        )
        result = orchestrator.run(resolved_run_id, resume=resume)
        typer.echo(format_summary(result))
        if report is not None:
            report.write_text(format_json(result), encoding="utf-8", newline="\n")
        raise typer.Exit(code=_exit_code(result))
    except typer.Exit:
        raise
    except (DqdiffError, ValueError, KeyError, OSError, TypeError, AttributeError) as exc:
        _fail(exc, secrets)
    finally:
        if session is not None:
            session.close()
        if store is not None:
            store.close()


@app.command("cleanup")
def cleanup(
    state: Annotated[Path, typer.Option("--state")],
    run_id: Annotated[str, typer.Option("--run-id")],
    temp_dir: Annotated[Path, typer.Option("--temp-dir")] = Path(".dqdiff-tmp"),
) -> None:
    del state
    try:
        root = staging_root(temp_dir, run_id)
        if root.exists():
            shutil.rmtree(root)
        typer.echo(f"cleaned run {run_id}")
    except (DqdiffError, ValueError, OSError) as exc:
        _fail(exc)


def main() -> None:
    app()
