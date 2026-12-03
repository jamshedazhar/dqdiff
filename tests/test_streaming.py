import duckdb
import pyarrow as pa

from dqdiff.config.models import ConnectionConfig
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase
from dqdiff.connectors.shared import batched_in_scan
from dqdiff.runtime.memory_guard import MemoryGuard, guard_reader


class Fixture(DuckDBCatalogBase):
    def _prepare(self, connection: duckdb.DuckDBPyConnection) -> None:
        connection.execute("CREATE TABLE t AS SELECT * FROM range(5)")

    def attach_sql(self) -> str:
        return ""


def test_duckdb_execute_arrow_returns_batches():
    connector = Fixture(ConnectionConfig(type="fake", options={"arrow_batch_size": 2}), {})
    connector.connect()
    try:
        reader = connector.execute_arrow("SELECT * FROM t")
        assert reader.read_next_batch().num_rows == 2
        assert reader.read_all().num_rows == 3
    finally:
        connector.close()


def test_guard_is_called_once_per_batch():
    calls = []

    def batches():
        yield pa.record_batch({"id": [1, 2]})
        yield pa.record_batch({"id": [3, 4]})

    schema = pa.schema([("id", pa.int64())])
    reader = pa.RecordBatchReader.from_batches(schema, batches())
    guard = MemoryGuard(lambda: calls.append("check") or 0, limit_percent=100, total_bytes=1000)
    guarded = guard_reader(reader, guard)

    rows = [batch.num_rows for batch in guarded]

    assert rows == [2, 2]
    assert len(calls) == 2


def test_batched_in_scan_starts_with_only_the_first_query():
    executed = []

    def execute(sql: str):
        executed.append(sql)
        return pa.table({"id": [0, 1]}).to_reader()

    keys = pa.table({"id": [1, 2, 3, 4, 5]})
    reader = batched_in_scan(
        execute,
        "t",
        ["id"],
        keys,
        ["id"],
        lambda name: name,
        batch_size=2,
    )

    assert len(executed) == 1
    assert reader.read_all().num_rows == 6
    assert len(executed) == 3
