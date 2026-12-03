from collections.abc import Sequence

import duckdb
import pyarrow as pa

from dqdiff.config.models import SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition


def quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


class FakeConnector(Connector):
    dialect_name = "fake"

    def __init__(
        self,
        tables: dict[str, pa.Table],
        partitions: dict[str, list[Partition]] | None = None,
    ) -> None:
        self.tables = tables
        self.partitions = partitions or {}

    def connect(self) -> None:
        pass

    def close(self) -> None:
        pass

    def _table(self, ref: SourceRef) -> pa.Table:
        if ref.table is None:
            raise ValueError("fake connector requires a table reference")
        return self.tables[ref.table]

    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]:
        return [
            ColumnInfo(field.name, str(field.type), field.nullable)
            for field in self._table(ref).schema
        ]

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        return list(self.partitions.get(ref.table or "", []))

    def estimate_rows(self, ref: SourceRef) -> int | None:
        return self._table(ref).num_rows

    def execute_arrow(self, sql: str) -> pa.RecordBatchReader:
        connection = duckdb.connect()
        connection.execute("SET TimeZone='UTC'")
        for name, table in self.tables.items():
            connection.register(name, table)
        return connection.sql(sql).to_arrow_reader(10_000)

    def scan_by_keys(
        self,
        ref: SourceRef,
        key_columns: Sequence[str],
        keys: pa.Table,
        columns: Sequence[str],
    ) -> pa.RecordBatchReader:
        connection = duckdb.connect()
        connection.execute("SET TimeZone='UTC'")
        connection.register("data", self._table(ref))
        connection.register("keys", keys)
        projection = ", ".join(f"data.{quote(column)}" for column in columns) or "data.*"
        join = " AND ".join(
            f"data.{quote(column)} IS NOT DISTINCT FROM keys.{quote(column)}"
            for column in key_columns
        )
        sql = f"SELECT {projection} FROM data JOIN keys ON {join}"
        return connection.sql(sql).to_arrow_reader(10_000)
