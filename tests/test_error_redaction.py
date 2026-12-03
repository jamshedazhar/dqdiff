from pathlib import Path

import pyarrow as pa

from dqdiff.config.models import (
    ConnectionConfig,
    MappingConfig,
    RuntimeConfig,
    SourceRef,
    TableMapping,
)
from dqdiff.connectors.fake import FakeConnector
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.dialects.registry import DialectRegistry
from dqdiff.engine.compare import DiffSummary, FakeDiffEngine
from dqdiff.engine.orchestrator import Orchestrator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.state.store import StateStore


class BoomConnector(FakeConnector):
    def connect(self):
        raise RuntimeError("attach failed Password=TOP_SECRET row='SECRET_ROW'")


def test_errors_are_redacted_in_report_and_state(tmp_path: Path):
    config = MappingConfig(
        connections={
            "src": ConnectionConfig(type="fake"),
            "dst": ConnectionConfig(type="fake"),
        },
        runtime=RuntimeConfig(temp_dir=tmp_path / "temp"),
        tables=[
            TableMapping(
                name="t",
                source=SourceRef(connection="src", table="t"),
                destination=SourceRef(connection="dst", table="t"),
                key=["id"],
            )
        ],
    )
    registry = ConnectorRegistry()
    registry.register(
        "fake",
        lambda connection, secrets: (
            BoomConnector({})
            if connection is config.connections["src"]
            else FakeConnector({"t": pa.table({"id": [1]})})
        ),
    )
    dialects = DialectRegistry()
    dialects.register("fake", DuckDBDialect)
    state = StateStore(tmp_path / "state.duckdb")
    session = DuckDBSession(config.runtime)
    report = Orchestrator(
        config,
        state,
        registry,
        dialects,
        session,
        FakeDiffEngine(DiffSummary(0, 0, 0, 0)),
        secrets={"src": {"password": "TOP_SECRET"}},
    ).run("r1")

    message = report.tables[0].error
    assert "TOP_SECRET" not in message
    assert "SECRET_ROW" not in message
    assert "***" in message

    stored = state.connection.execute(
        "SELECT error FROM table_runs WHERE run_id='r1' AND table_name='t'"
    ).fetchone()[0]
    assert "TOP_SECRET" not in stored
    assert "SECRET_ROW" not in stored
    state.close()
    session.close()
