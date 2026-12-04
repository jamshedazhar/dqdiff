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
from dqdiff.report.summary import format_summary
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.state.store import StateStore


def run_fake(
    tmp_path: Path,
    left_rows,
    right_rows,
    key=("id",),
    mode="tiered",
    max_rows=10,
):
    config = MappingConfig(
        connections={
            "src": ConnectionConfig(type="fake", options={"side": "left"}),
            "dst": ConnectionConfig(type="fake", options={"side": "right"}),
        },
        runtime=RuntimeConfig(temp_dir=tmp_path / "temp", max_rows_per_chunk=max_rows),
        tables=[
            TableMapping(
                name="sales.orders",
                source=SourceRef(connection="src", table="orders"),
                destination=SourceRef(connection="dst", table="orders"),
                key=list(key) if key else None,
                mode=mode,
            )
        ],
    )
    registry = ConnectorRegistry()
    registry.register(
        "fake",
        lambda connection, secrets: FakeConnector(
            {"orders": pa.table(left_rows if connection.options["side"] == "left" else right_rows)}
        ),
    )
    dialects = DialectRegistry()
    dialects.register("fake", DuckDBDialect)
    state = StateStore(tmp_path / "state.duckdb")
    session = DuckDBSession(config.runtime)
    diff = FakeDiffEngine(DiffSummary(identical=1, different=1, left_only=1, right_only=1))
    report = Orchestrator(config, state, registry, dialects, session, diff).run(run_id="r1")
    return report, diff, state, session


def test_keyed_run_reports_all_difference_classes(tmp_path):
    report, diff, state, session = run_fake(
        tmp_path,
        {
            "id": [1, 2, 3],
            "name": ["same", "SECRET_LEFT_VALUE", "left-diff"],
        },
        {
            "id": [1, 3, 4],
            "name": ["same", "right-diff", "SECRET_RIGHT_VALUE"],
        },
    )

    table = report.tables[0]
    assert table.status == "mismatch"
    assert (table.different, table.left_only, table.right_only) == (1, 1, 1)
    assert len(diff.calls) == 1
    assert report.runtime is not None
    assert report.runtime.duckdb_memory_limit == "40%"
    assert report.runtime.rss_guard_percent == 70
    assert report.runtime.peak_rss_bytes > 0
    text = format_summary(report)
    assert "SECRET_LEFT_VALUE" not in text
    assert "SECRET_RIGHT_VALUE" not in text
    assert not (tmp_path / "temp" / "staging" / "r1").exists()
    state.close()
    session.close()


def test_keyless_run_reports_hash_level_counts(tmp_path):
    report, diff, state, session = run_fake(
        tmp_path,
        {"id": [1, 2], "name": ["SECRET_A", "shared"]},
        {"id": [3, 2], "name": ["SECRET_B", "shared"]},
        key=None,
        mode="keyless",
    )

    table = report.tables[0]
    assert table.status == "mismatch"
    assert (table.different, table.left_only, table.right_only) == (0, 1, 1)
    assert diff.calls == []
    state.close()
    session.close()


def test_schema_mismatch_stops_before_data_scan(tmp_path):
    report, diff, state, session = run_fake(
        tmp_path,
        {"id": [1], "name": ["same"], "extra": ["only-left"]},
        {"id": [1], "name": ["same"]},
    )

    assert report.status == "error"
    assert report.tables[0].status == "incompatible"
    assert any(
        column["name"] == "extra" and column["status"] == "left_only" for column in report.tables[0].schema_columns
    )
    assert diff.calls == []
    state.close()
    session.close()
