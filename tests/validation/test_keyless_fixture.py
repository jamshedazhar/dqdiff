import pyarrow as pa
from e2e_lib.cases import cases_for, matches
from e2e_lib.datasets import EdgeDataset

from dqdiff.config.models import ConnectionConfig, MappingConfig, RuntimeConfig, SourceRef, TableMapping
from dqdiff.connectors.fake import FakeConnector
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.dialects.registry import DialectRegistry
from dqdiff.engine.compare import DiffSummary, FakeDiffEngine
from dqdiff.engine.orchestrator import Orchestrator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.state.store import StateStore


def test_edge_keyless_expectation_matches_fixture(tmp_path):
    dataset = EdgeDataset(light_rows=20)
    try:
        table = dataset.table_sources(include_volume=False)["e2e_edge_types"]
        bad_table = dataset.table_sources(include_volume=False)["e2e_edge_types_bad"]
        base = pa.Table.from_batches(list(table.batches()))
        bad = pa.Table.from_batches(list(bad_table.batches()))
    finally:
        dataset.close()

    config = MappingConfig(
        connections={
            "src": ConnectionConfig(type="fake", options={"side": "left"}),
            "dst": ConnectionConfig(type="fake", options={"side": "right"}),
        },
        runtime=RuntimeConfig(temp_dir=tmp_path / "temp", max_rows_per_chunk=100, duckdb_memory_limit="1GB"),
        tables=[
            TableMapping(
                name="edge",
                source=SourceRef(connection="src", table="edge"),
                destination=SourceRef(connection="dst", table="edge"),
                mode="keyless",
                single_chunk=True,
            )
        ],
    )
    registry = ConnectorRegistry()
    registry.register(
        "fake",
        lambda connection, secrets: FakeConnector({"edge": base if connection.options["side"] == "left" else bad}),
    )
    dialects = DialectRegistry()
    dialects.register("fake", DuckDBDialect)
    state = StateStore(tmp_path / "state.duckdb")
    session = DuckDBSession(config.runtime)
    try:
        report = Orchestrator(
            config,
            state,
            registry,
            dialects,
            session,
            FakeDiffEngine(DiffSummary(0, 0, 0, 0)),
        ).run("r1")
    finally:
        session.close()
        state.close()

    outcome = report.tables[0]
    case = next(case for case in cases_for("edge", include_volume=True) if case.id == "types_keyless")
    passed, reason = matches(
        {
            "status": outcome.status,
            "different": outcome.different,
            "left_only": outcome.left_only,
            "right_only": outcome.right_only,
        },
        case.expected,
    )
    assert (outcome.left_only, outcome.right_only, outcome.different) == (2, 2, 0)
    assert passed, reason
