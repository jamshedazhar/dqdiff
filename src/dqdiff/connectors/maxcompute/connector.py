from collections.abc import Sequence

import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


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
            return pa.Table.from_batches(list(reader)).to_reader()
        finally:
            reader.close()

    def scan_by_keys(
        self,
        ref: SourceRef,
        key_columns: Sequence[str],
        keys: pa.Table,
        columns: Sequence[str],
    ) -> pa.RecordBatchReader:
        if ref.table is None:
            raise ValueError("table reference is required")
        projection = ", ".join(f"`{column}`" for column in columns)
        key_sql = ", ".join(f"`{column}`" for column in key_columns)
        rows = keys.to_pylist()
        values = ", ".join(
            "(" + ", ".join(literal(str(row[column])) for column in key_columns) + ")"
            for row in rows
        )
        sql = f"SELECT {projection} FROM `{ref.table}` WHERE ({key_sql}) IN ({values})"
        return self.execute_arrow(sql)
