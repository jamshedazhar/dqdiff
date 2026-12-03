import os
from collections.abc import Sequence
from pathlib import Path

import duckdb
import pyarrow as pa
import pytest

from dqdiff.config.models import (
    ConnectionConfig,
    MappingConfig,
    RuntimeConfig,
    SourceRef,
    TableMapping,
)
from dqdiff.connectors.base import ColumnInfo, Connector, Partition
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.dialects.registry import DialectRegistry
from dqdiff.engine.compare import DiffSummary, FakeDiffEngine
from dqdiff.engine.orchestrator import Orchestrator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.state.store import StateStore


class SyntheticConnector(Connector):
    dialect_name = "duckdb"

    def __init__(self, rows: int, changed_id: int | None = None) -> None:
        self.rows = rows
        self.changed_id = changed_id
        self.queries: list[str] = []
        self._connection: duckdb.DuckDBPyConnection | None = None

    def connect(self) -> None:
        changed = "NULL" if self.changed_id is None else str(self.changed_id)
        self._connection = duckdb.connect()
        self._connection.execute(
            f"""
            CREATE VIEW events AS
            SELECT
                i::BIGINT AS id,
                CASE WHEN i = {changed} THEN 'changed'
                     ELSE 'name-' || (i % 1000)::VARCHAR END AS name,
                (i % 97)::INTEGER AS bucket,
                md5(i::VARCHAR) AS payload
            FROM range({self.rows}) t(i)
            """
        )

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]:
        schema = self._connection.sql("SELECT * FROM events LIMIT 0").to_arrow_table().schema
        return [
            ColumnInfo(field.name, str(field.type), field.nullable and field.name != "id")
            for field in schema
        ]

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        return []

    def estimate_rows(self, ref: SourceRef) -> int | None:
        return self.rows

    def execute_arrow(self, sql: str) -> pa.RecordBatchReader:
        self.queries.append(sql)
        return self._connection.sql(sql).to_arrow_table().to_reader()

    def scan_by_keys(
        self,
        ref: SourceRef,
        key_columns: Sequence[str],
        keys: pa.Table,
        columns: Sequence[str],
    ) -> pa.RecordBatchReader:
        self._connection.register("keys", keys)
        projection = ", ".join(f'data."{column}"' for column in columns)
        join = " AND ".join(f'data."{column}" = keys."{column}"' for column in key_columns)
        return (
            self._connection.sql(f"SELECT {projection} FROM events data JOIN keys ON {join}")
            .to_arrow_table()
            .to_reader()
        )


def run_synthetic(tmp_path: Path, rows: int, max_rows: int, changed_id: int | None = None):
    config = MappingConfig(
        connections={
            "src": ConnectionConfig(type="synthetic", options={"side": "left"}),
            "dst": ConnectionConfig(type="synthetic", options={"side": "right"}),
        },
        runtime=RuntimeConfig(
            temp_dir=tmp_path / "temp",
            max_rows_per_chunk=max_rows,
            duckdb_memory_limit="1GB",
            max_temp_bytes="2GB",
        ),
        tables=[
            TableMapping(
                name="events",
                source=SourceRef(connection="src", table="events"),
                destination=SourceRef(connection="dst", table="events"),
                key=["id"],
            )
        ],
    )
    created = []
    registry = ConnectorRegistry()

    def factory(connection, secrets):
        connector = SyntheticConnector(
            rows, changed_id if connection.options["side"] == "right" else None
        )
        created.append(connector)
        return connector

    registry.register("synthetic", factory)
    dialects = DialectRegistry()
    dialects.register("duckdb", DuckDBDialect)
    state = StateStore(tmp_path / "state.duckdb")
    session = DuckDBSession(config.runtime)
    diff = FakeDiffEngine(DiffSummary(0, 1, 0, 0))
    report = Orchestrator(config, state, registry, dialects, session, diff).run(run_id="r1")
    return report, created, state, session


def assert_no_data_at_rest(tmp_path: Path) -> None:
    staging = tmp_path / "temp" / "staging"
    assert not (staging / "r1").exists()
    assert not staging.exists() or not any(staging.iterdir())
    assert list((tmp_path / "temp").rglob("*.parquet")) == []


def test_100k_rows_chunked_and_cleaned(tmp_path):
    report, connectors, state, session = run_synthetic(
        tmp_path, rows=100_000, max_rows=25_000, changed_id=50_000
    )

    assert report.tables[0].status == "mismatch"
    assert report.tables[0].chunks == 4
    assert report.tables[0].different == 1
    assert any("row_checksum" in query for query in connectors[0].queries)
    assert_no_data_at_rest(tmp_path)
    state.close()
    session.close()


@pytest.mark.scale
def test_10m_rows_chunked_with_segment_prepass(tmp_path):
    report, connectors, state, session = run_synthetic(
        tmp_path, rows=10_000_000, max_rows=1_000_000
    )

    assert report.status == "clean"
    assert report.tables[0].chunks == 10
    assert any("row_checksum" in query for query in connectors[0].queries)
    memory_limit = session.connection.execute("SELECT current_setting('memory_limit')").fetchone()[
        0
    ]
    assert "unlimited" not in memory_limit.lower()
    assert_no_data_at_rest(tmp_path)
    state.close()
    session.close()


@pytest.mark.scale
@pytest.mark.skipif(
    os.environ.get("DQDIFF_SCALE_100M") != "1",
    reason="set DQDIFF_SCALE_100M=1 to run the 100M-row validation",
)
def test_100m_rows_opt_in(tmp_path):
    report, connectors, state, session = run_synthetic(
        tmp_path, rows=100_000_000, max_rows=5_000_000
    )

    assert report.status == "clean"
    assert report.tables[0].chunks == 20
    assert any("row_checksum" in query for query in connectors[0].queries)
    assert_no_data_at_rest(tmp_path)
    state.close()
    session.close()
