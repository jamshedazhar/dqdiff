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


def mapping(tmp_path: Path, key: list[str] | None, mode: str = "tiered") -> MappingConfig:
    return MappingConfig(
        connections={
            "src": ConnectionConfig(type="fake", options={"side": "left"}),
            "dst": ConnectionConfig(type="fake", options={"side": "right"}),
        },
        runtime=RuntimeConfig(temp_dir=tmp_path / "temp", max_rows_per_chunk=2),
        tables=[
            TableMapping(
                name="t",
                source=SourceRef(connection="src", table="t"),
                destination=SourceRef(connection="dst", table="t"),
                key=key,
                mode=mode,
            )
        ],
    )


def build(tmp_path, left_rows, right_rows, key=("id",), mode="tiered"):
    registry = ConnectorRegistry()
    registry.register(
        "fake",
        lambda connection, secrets: FakeConnector(
            {"t": pa.table(left_rows if connection.options["side"] == "left" else right_rows)}
        ),
    )
    dialects = DialectRegistry()
    dialects.register("fake", DuckDBDialect)
    state = StateStore(tmp_path / "state.duckdb")
    session = DuckDBSession(mapping(tmp_path, list(key) if key else None, mode).runtime)
    diff = FakeDiffEngine(DiffSummary(0, 1, 0, 0))
    orchestrator = Orchestrator(
        mapping(tmp_path, list(key) if key else None, mode),
        state,
        registry,
        dialects,
        session,
        diff,
    )
    return orchestrator, state, session, diff


def test_clean_table(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [1, 2], "name": ["a", "b"]},
    )
    report = orchestrator.run(run_id="r1")
    assert report.tables[0].status == "clean", report.tables[0].error
    assert diff.calls == []
    state.close()
    session.close()


def test_mismatch_drills_down(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [1, 2], "name": ["a", "c"]},
    )
    report = orchestrator.run(run_id="r1")
    assert report.tables[0].status == "mismatch", report.tables[0].error
    assert len(diff.calls) == 1
    state.close()
    session.close()


def test_keyless_skips_drilldown(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1], "name": ["a"]},
        {"id": [1], "name": ["b"]},
        key=None,
    )
    report = orchestrator.run(run_id="r1")
    assert report.tables[0].status == "mismatch", report.tables[0].error
    assert diff.calls == []
    state.close()
    session.close()


def test_schema_only_does_not_scan_data(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1], "name": ["a"]},
        {"id": [1], "name": ["b"]},
        mode="schema_only",
    )
    report = orchestrator.run(run_id="r1")
    assert report.tables[0].status == "schema_only"
    assert diff.calls == []
    state.close()
    session.close()


def test_resume_skips_completed_chunks(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [1, 2], "name": ["a", "b"]},
    )
    orchestrator.run(run_id="r1")
    report = orchestrator.run(run_id="r1", resume=True)
    assert report.status == "clean", report.tables[0].error
    state.close()
    session.close()
