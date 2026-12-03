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


def config(tmp_path: Path, max_rows: int = 10, key=("id",)) -> MappingConfig:
    return MappingConfig(
        connections={
            "src": ConnectionConfig(type="fake", options={"side": "left"}),
            "dst": ConnectionConfig(type="fake", options={"side": "right"}),
        },
        runtime=RuntimeConfig(temp_dir=tmp_path / "temp", max_rows_per_chunk=max_rows),
        tables=[
            TableMapping(
                name="t",
                source=SourceRef(connection="src", table="t"),
                destination=SourceRef(connection="dst", table="t"),
                key=list(key) if key else None,
            )
        ],
    )


def orchestrator(
    tmp_path: Path,
    state: StateStore,
    session: DuckDBSession,
    left_rows,
    right_rows,
    max_rows: int = 10,
    key=("id",),
):
    registry = ConnectorRegistry()
    registry.register(
        "fake",
        lambda connection, secrets: FakeConnector(
            {"t": pa.table(left_rows if connection.options["side"] == "left" else right_rows)}
        ),
    )
    dialects = DialectRegistry()
    dialects.register("fake", DuckDBDialect)
    return Orchestrator(
        config(tmp_path, max_rows, key),
        state,
        registry,
        dialects,
        session,
        FakeDiffEngine(DiffSummary(0, 1, 0, 0)),
    )


def test_partial_resume_preserves_prior_mismatch(tmp_path: Path):
    state = StateStore(tmp_path / "state.duckdb")
    session = DuckDBSession(config(tmp_path, 2).runtime)
    first = orchestrator(
        tmp_path,
        state,
        session,
        {"id": [1, 2, 3, 4], "name": ["X", "b", "c", "d"]},
        {"id": [1, 2, 3, 4], "name": ["a", "b", "c", "d"]},
        max_rows=2,
    )
    assert first.run("r1").status == "mismatch"
    state.connection.execute(
        "UPDATE chunks SET status='keyhash' "
        "WHERE chunk_id=("
        "SELECT chunk_id FROM chunks ORDER BY chunk_id LIMIT 1 OFFSET 1)"
    )

    resumed = orchestrator(
        tmp_path,
        state,
        session,
        {"id": [1, 2, 3, 4], "name": ["X", "b", "c", "d"]},
        {"id": [1, 2, 3, 4], "name": ["a", "b", "c", "d"]},
        max_rows=2,
    ).run("r1", resume=True)

    assert resumed.status == "mismatch"
    assert resumed.tables[0].different == 1
    state.close()
    session.close()


def test_resume_after_planning_error_is_not_clean(tmp_path: Path):
    state = StateStore(tmp_path / "state.duckdb")
    cfg = config(tmp_path, max_rows=10, key=None)
    session = DuckDBSession(cfg.runtime)
    rows = {"id": list(range(100)), "name": ["x"] * 100}
    first = orchestrator(tmp_path, state, session, rows, rows, max_rows=10, key=None)
    report = first.run("r1")
    assert report.status == "error"

    resumed = orchestrator(tmp_path, state, session, rows, rows, max_rows=10, key=None).run(
        "r1", resume=True
    )

    assert resumed.status == "error"
    state.close()
    session.close()


def test_resume_preserves_duplicate_only_mismatch(tmp_path: Path):
    state = StateStore(tmp_path / "state.duckdb")
    session = DuckDBSession(config(tmp_path).runtime)
    rows = {"id": [1, 1], "name": ["a", "b"]}
    first = orchestrator(tmp_path, state, session, rows, rows)
    assert first.run("r1").status == "mismatch"

    resumed = orchestrator(tmp_path, state, session, rows, rows).run("r1", resume=True)

    assert resumed.status == "mismatch"
    assert resumed.tables[0].duplicate_keys > 0
    state.close()
    session.close()


def test_schema_drift_invalidates_completed_chunks(tmp_path: Path):
    state = StateStore(tmp_path / "state.duckdb")
    session = DuckDBSession(config(tmp_path).runtime)
    clean = orchestrator(
        tmp_path,
        state,
        session,
        {"id": [1], "name": ["a"]},
        {"id": [1], "name": ["a"]},
    )
    assert clean.run("r1").status == "clean"

    drifted = orchestrator(
        tmp_path,
        state,
        session,
        {"id": [1], "name": ["a"], "extra": ["left"]},
        {"id": [1], "name": ["a"], "extra": ["right"]},
    ).run("r1", resume=True)

    assert drifted.status == "mismatch"
    state.close()
    session.close()


def test_resume_rebuilds_when_chunk_plan_changes(tmp_path: Path):
    state = StateStore(tmp_path / "state.duckdb")
    session = DuckDBSession(config(tmp_path, 2).runtime)
    first = orchestrator(
        tmp_path,
        state,
        session,
        {"id": [1, 2, 3, 4], "name": ["a", "b", "c", "d"]},
        {"id": [1, 2, 3, 4], "name": ["a", "b", "c", "d"]},
        max_rows=2,
    ).run("r1")
    resumed = orchestrator(
        tmp_path,
        state,
        session,
        {"id": list(range(1, 11)), "name": [str(value) for value in range(1, 11)]},
        {"id": list(range(1, 11)), "name": [str(value) for value in range(1, 11)]},
        max_rows=2,
    ).run("r1", resume=True)

    assert first.status == "clean"
    assert resumed.status == "clean"
    assert resumed.tables[0].rows_scanned == 20
    state.close()
    session.close()
