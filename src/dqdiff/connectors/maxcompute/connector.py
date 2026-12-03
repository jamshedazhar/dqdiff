from collections.abc import Sequence

import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition
from dqdiff.connectors.query import columns_from_query, query_table_sql


def literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    return "'" + str(value).replace("'", "''") + "'"


class MaxComputeConnector(Connector):
    dialect_name = "maxcompute"

    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        self.config = connection
        self.secrets = secrets
        self._client = None

    def connect(self) -> None:
        import odps
        from odps import options

        access_id = self.secrets.get("access_key_id")
        access_key = self.secrets.get("access_key_secret")
        self._client = odps.ODPS(
            access_id=access_id,
            access_key=access_key,
            project=self.config.options.get("project"),
            endpoint=self.config.options.get("endpoint"),
        )
        options.tunnel.use_instance_tunnel = True
        options.tunnel.limit_instance_tunnel = False

    def close(self) -> None:
        self._client = None

    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]:
        if self._client is None:
            raise RuntimeError("connector is not connected")
        if ref.query is not None:
            return columns_from_query(self, ref)
        table = self._client.get_table(ref.table)
        return [
            ColumnInfo(column.name, str(column.type), getattr(column, "nullable", True))
            for column in table.schema.columns
        ]

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        return []

    def estimate_rows(self, ref: SourceRef) -> int | None:
        return None

    def execute_arrow(self, sql: str) -> pa.RecordBatchReader:
        if self._client is None:
            raise RuntimeError("connector is not connected")
        instance = self._client.execute_sql(sql)
        reader = instance.open_reader(tunnel=True, limit=False, arrow=True)
        try:
            batches = list(reader)
            schema = getattr(reader, "schema", None)
            if not batches and schema is not None:
                return pa.Table.from_batches([], schema=schema).to_reader()
            return pa.Table.from_batches(batches).to_reader()
        finally:
            reader.close()

    def scan_by_keys(
        self,
        ref: SourceRef,
        key_columns: Sequence[str],
        keys: pa.Table,
        columns: Sequence[str],
    ) -> pa.RecordBatchReader:
        if ref.table is None and ref.query is None:
            raise ValueError("table or query reference is required")
        relation = query_table_sql(ref) if ref.query is not None else f"`{ref.table}`"
        projection = ", ".join(f"`{column}`" for column in columns)
        key_sql = ", ".join(f"`{column}`" for column in key_columns)
        rows = keys.to_pylist()
        values = ", ".join(
            "(" + ", ".join(literal(row[column]) for column in key_columns) + ")" for row in rows
        )
        sql = f"SELECT {projection} FROM {relation} WHERE ({key_sql}) IN ({values})"
        return self.execute_arrow(sql)
