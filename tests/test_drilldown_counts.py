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


def test_drilldown_does_not_erase_one_sided_counts(tmp_path: Path):
    config = MappingConfig(
        connections={
            "src": ConnectionConfig(type="fake", options={"side": "left"}),
            "dst": ConnectionConfig(type="fake", options={"side": "right"}),
        },
        runtime=RuntimeConfig(temp_dir=tmp_path / "temp", max_rows_per_chunk=10),
        tables=[
            TableMapping(
                name="t",
                source=SourceRef(connection="src", table="t"),
                destination=SourceRef(connection="dst", table="t"),
                key=["id"],
            )
        ],
    )
    left = {"id": [1, 2, 3], "name": ["same", "left", "left-diff"]}
    right = {"id": [1, 3, 4], "name": ["same", "right-diff", "right"]}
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
        FakeDiffEngine(DiffSummary(identical=1, different=1, left_only=0, right_only=0)),
    ).run("r1")

    table = report.tables[0]
    assert table.different == 1
    assert table.left_only == 1
    assert table.right_only == 1
    state.close()
    session.close()
