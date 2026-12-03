from pathlib import Path

import pyarrow as pa
import pytest

from dqdiff.config.models import (
    CompareOptions,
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


def mapping(
    tmp_path: Path,
    key: list[str] | None,
    mode: str = "tiered",
    column_map: dict[str, str] | None = None,
    exclude_columns: list[str] | None = None,
    compare: CompareOptions | None = None,
    max_temp_bytes: str = "50GB",
) -> MappingConfig:
    return MappingConfig(
        connections={
            "src": ConnectionConfig(type="fake", options={"side": "left"}),
            "dst": ConnectionConfig(type="fake", options={"side": "right"}),
        },
        runtime=RuntimeConfig(
            temp_dir=tmp_path / "temp",
            max_rows_per_chunk=2,
            max_temp_bytes=max_temp_bytes,
        ),
        tables=[
            TableMapping(
                name="t",
                source=SourceRef(connection="src", table="t"),
                destination=SourceRef(connection="dst", table="t"),
                key=key,
                mode=mode,
                column_map=column_map or {},
                exclude_columns=exclude_columns or [],
                compare=compare or CompareOptions(),
            )
        ],
    )


def build(
    tmp_path,
    left_rows,
    right_rows,
    key=("id",),
    mode="tiered",
    column_map=None,
    exclude_columns=None,
    compare=None,
    max_temp_bytes="50GB",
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
    state = StateStore(tmp_path / "state.duckdb")
    config = mapping(
        tmp_path,
        list(key) if key else None,
        mode,
        column_map,
        exclude_columns,
        compare,
        max_temp_bytes,
    )
    session = DuckDBSession(config.runtime)
    diff = FakeDiffEngine(DiffSummary(0, 1, 0, 0))
    orchestrator = Orchestrator(config, state, registry, dialects, session, diff)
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


def test_connections_are_reused_across_tables(tmp_path):
    opened = []
    closed = []

    class CountingFake(FakeConnector):
        def close(self):
            closed.append(self)

    def factory(connection, secrets):
        opened.append(connection.options["side"])
        rows = {"id": [1], "name": ["a"]}
        return CountingFake({"t": pa.table(rows)})

    registry = ConnectorRegistry()
    registry.register("fake", factory)
    dialects = DialectRegistry()
    dialects.register("fake", DuckDBDialect)
    state = StateStore(tmp_path / "state.duckdb")
    config = mapping(tmp_path, ["id"])
    config.tables = [
        config.tables[0].model_copy(update={"name": f"t{index}"}) for index in range(3)
    ]
    session = DuckDBSession(config.runtime)
    orchestrator = Orchestrator(
        config, state, registry, dialects, session, FakeDiffEngine(DiffSummary(0, 0, 0, 0))
    )
    orchestrator.run(run_id="r1")

    assert opened == ["left", "right"]
    assert len(closed) == 2
    state.close()
    session.close()


def test_budget_failure_maps_to_error_budget(tmp_path):
    orchestrator, state, session, _ = build(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [1, 2], "name": ["x", "y"]},
        max_temp_bytes="1B",
    )
    report = orchestrator.run(run_id="r1")

    assert report.tables[0].status == "error_budget", report.tables[0].error
    state.close()
    session.close()


def test_exact_mode_drills_clean_chunks(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [1, 2], "name": ["a", "b"]},
        mode="exact",
    )
    report = orchestrator.run(run_id="r1")

    assert report.tables[0].status == "mismatch", report.tables[0].error
    assert len(diff.calls) == 1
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


def test_reordered_columns_are_hash_equivalent(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1], "name": ["same"], "note": ["same"]},
        {"note": ["same"], "id": [1], "name": ["same"]},
    )

    report = orchestrator.run(run_id="r1")

    assert report.tables[0].status == "clean", report.tables[0].error
    assert diff.calls == []
    state.close()
    session.close()


def test_excluded_columns_do_not_affect_fingerprints(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1], "name": ["same"], "ingest_ts": ["left"]},
        {"id": [1], "name": ["same"], "ingest_ts": ["right"]},
        exclude_columns=["ingest_ts"],
    )

    report = orchestrator.run(run_id="r1")

    assert report.tables[0].status == "clean", report.tables[0].error
    assert diff.calls == []
    state.close()
    session.close()


def test_compare_columns_subset_limits_the_row_hash(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1], "name": ["same"], "note": ["left"]},
        {"id": [1], "name": ["same"], "note": ["right"]},
        compare=CompareOptions(columns=["name"]),
    )

    report = orchestrator.run(run_id="r1")

    assert report.tables[0].status == "clean", report.tables[0].error
    assert diff.calls == []
    state.close()
    session.close()


def test_duplicate_keys_are_reported_without_drilldown(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1, 1], "name": ["a", "b"]},
        {"id": [1], "name": ["a"]},
    )

    report = orchestrator.run(run_id="r1")

    assert report.tables[0].status == "mismatch"
    assert report.tables[0].duplicate_keys > 0
    assert diff.calls == []
    state.close()
    session.close()


def test_column_map_uses_physical_names_per_side(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"cust_id": [1, 2], "name": ["a", "b"]},
        {"customer_id": [1, 2], "name": ["a", "c"]},
        key=("customer_id",),
        column_map={"cust_id": "customer_id"},
    )

    report = orchestrator.run(run_id="r1")

    assert report.tables[0].status == "mismatch", report.tables[0].error
    assert report.tables[0].different == 1
    assert len(diff.calls) == 1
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


def test_resume_preserves_mismatch_counts(tmp_path):
    orchestrator, state, session, diff = build(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [1, 2], "name": ["a", "c"]},
    )
    orchestrator.run(run_id="r1")
    report = orchestrator.run(run_id="r1", resume=True)

    assert report.status == "mismatch"
    assert report.tables[0].different == 1
    assert len(diff.calls) == 1
    state.close()
    session.close()


def test_run_rejects_path_traversal_run_id(tmp_path):
    orchestrator, state, session, _ = build(
        tmp_path,
        {"id": [1], "name": ["a"]},
        {"id": [1], "name": ["a"]},
    )

    with pytest.raises(ValueError, match="run_id"):
        orchestrator.run(run_id="../victim")
    state.close()
    session.close()


def test_resume_rejects_unknown_run(tmp_path):
    orchestrator, state, session, _ = build(
        tmp_path,
        {"id": [1], "name": ["a"]},
        {"id": [1], "name": ["a"]},
    )

    with pytest.raises(ValueError, match="unknown run"):
        orchestrator.run(run_id="missing", resume=True)
    state.close()
    session.close()


def test_schema_only_reports_incompatible_schemas(tmp_path):
    registry = ConnectorRegistry()
    registry.register(
        "fake",
        lambda connection, secrets: FakeConnector(
            {
                "t": pa.table(
                    {"id": [1], "name": ["a"]}
                    if connection.options["side"] == "left"
                    else {"id": [1], "other": ["a"]}
                )
            }
        ),
    )
    dialects = DialectRegistry()
    dialects.register("fake", DuckDBDialect)
    state = StateStore(tmp_path / "state.duckdb")
    config = mapping(tmp_path, ["id"], mode="schema_only")
    session = DuckDBSession(config.runtime)
    report = Orchestrator(
        config, state, registry, dialects, session, FakeDiffEngine(DiffSummary(0, 0, 0, 0))
    ).run(run_id="r1")

    assert report.status == "mismatch"
    assert report.tables[0].status == "schema_mismatch"
    assert report.tables[0].schema_status == "incompatible"
    state.close()
    session.close()


def test_drilldown_can_clear_a_tolerance_mismatch(tmp_path):
    orchestrator, state, session, _ = build(
        tmp_path,
        {"id": [1], "name": ["a"]},
        {"id": [1], "name": ["b"]},
    )
    orchestrator.diff_engine = FakeDiffEngine(DiffSummary(1, 0, 0, 0))
    report = orchestrator.run(run_id="r1")

    assert report.status == "clean"
    assert report.tables[0].different == 0
    state.close()
    session.close()
