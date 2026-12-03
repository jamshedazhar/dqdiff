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
from dqdiff.planner.chunks import plan_chunks
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.state.store import StateStore


def mapping(tmp_path: Path, max_rows=10):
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
                key=["id"],
            )
        ],
    )


def run(tmp_path, left, right, max_rows=10):
    config = mapping(tmp_path, max_rows)
    registry = ConnectorRegistry()
    registry.register(
        "fake",
        lambda connection, secrets: FakeConnector(
            {"t": pa.table(left if connection.options["side"] == "left" else right)}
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
        FakeDiffEngine(DiffSummary(0, 1, 0, 0)),
    ).run("r1")
    return report, state, session


def test_mixed_null_key_chunk_is_planned():
    left = FakeConnector({"t": pa.table({"id": [None, 1], "name": ["a", "b"]})})
    right = FakeConnector({"t": pa.table({"id": [None, 1], "name": ["a", "b"]})})

    chunks = plan_chunks(
        SourceRef(connection="f", table="t"),
        left,
        SourceRef(connection="f", table="t"),
        right,
        ["id"],
        None,
        10,
    )

    assert any(
        any(
            predicate.op == "IS NULL" and predicate.column == "id" for predicate in chunk.predicates
        )
        for chunk in chunks
    )


def test_changed_null_key_row_is_a_mismatch(tmp_path: Path):
    report, state, session = run(
        tmp_path,
        {"id": [None, 1], "name": ["left", "same"]},
        {"id": [None, 1], "name": ["right", "same"]},
    )

    assert report.tables[0].status == "mismatch"
    state.close()
    session.close()


def test_numeric_looking_string_keys_are_all_covered(tmp_path: Path):
    left = {"id": [str(i) for i in range(1, 101)], "name": ["x"] * 100}
    right = {"id": [str(i) for i in range(1, 101)], "name": ["x"] * 99 + ["changed"]}

    report, state, session = run(tmp_path, left, right, max_rows=10)

    assert report.tables[0].status == "mismatch"
    state.close()
    session.close()
