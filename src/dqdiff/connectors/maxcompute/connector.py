from collections.abc import Sequence

import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition
from dqdiff.connectors.query import columns_from_query, query_table_sql
from dqdiff.connectors.shared import batched_in_scan


def _arrow_schema(schema: object) -> pa.Schema:
    fields = []
    for column in getattr(schema, "columns", ()):
        type_name = str(column.type).upper()
        if type_name.startswith("DECIMAL("):
            precision, scale = type_name[8:-1].split(",")
            arrow_type = pa.decimal128(int(precision), int(scale))
        elif type_name in {"BIGINT", "INT"}:
            arrow_type = pa.int64()
        elif type_name in {"SMALLINT", "TINYINT"}:
            arrow_type = pa.int32()
        elif type_name in {"DOUBLE", "FLOAT"}:
            arrow_type = pa.float64()
        elif type_name in {"BOOLEAN", "BOOL"}:
            arrow_type = pa.bool_()
        elif type_name == "DATETIME":
            arrow_type = pa.timestamp("ms")
        elif type_name.startswith("TIMESTAMP"):
            arrow_type = pa.timestamp("us")
        elif type_name == "DATE":
            arrow_type = pa.date32()
        elif type_name == "BINARY":
            arrow_type = pa.binary()
        else:
            arrow_type = pa.string()
        fields.append((column.name, arrow_type))
    return pa.schema(fields)


def _arrow_batches(value: object) -> list[pa.RecordBatch]:
    if isinstance(value, pa.RecordBatch):
        return [value]
    if isinstance(value, pa.Table):
        return value.to_batches()
    return pa.Table.from_pylist(list(value)).to_batches()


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
            secret_access_key=access_key,
            project=self.config.options.get("project"),
            endpoint=self.config.options.get("endpoint"),
        )
        options.tunnel.use_instance_tunnel = True
        options.tunnel.limit_instance_tunnel = False
        options.local_timezone = False

    def close(self) -> None:
        self._client = None

    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]:
        if self._client is None:
            raise RuntimeError("connector is not connected")
        if ref.query is not None:
            return columns_from_query(self, ref)
        table_name = f"{ref.database}.{ref.table}" if ref.database else ref.table
        table = self._client.get_table(table_name)
        schema = getattr(table, "table_schema", None) or table.schema
        return [
            ColumnInfo(
                column.name,
                str(column.type),
                getattr(column, "nullable", True),
                native_type=str(column.type),
            )
            for column in schema.columns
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
        iterator = iter(reader)
        try:
            first = next(iterator)
        except StopIteration:
            closer = getattr(reader, "close", None)
            if closer is not None:
                closer()
            schema = getattr(reader, "schema", None)
            if not isinstance(schema, pa.Schema):
                schema = _arrow_schema(schema)
            return pa.Table.from_batches([], schema=schema).to_reader()

        first_batches = _arrow_batches(first)
        schema = first_batches[0].schema if first_batches else getattr(reader, "schema", None)
        if not isinstance(schema, pa.Schema):
            schema = None

        def batches():
            try:
                yield from first_batches
                for item in iterator:
                    yield from _arrow_batches(item)
            finally:
                closer = getattr(reader, "close", None)
                if closer is not None:
                    closer()

        if schema is None:
            batches_list = list(batches())
            return pa.Table.from_batches(batches_list).to_reader()
        return pa.RecordBatchReader.from_batches(schema, batches())

    def scan_by_keys(
        self,
        ref: SourceRef,
        key_columns: Sequence[str],
        keys: pa.Table,
        columns: Sequence[str],
    ) -> pa.RecordBatchReader:
        if ref.table is None and ref.query is None:
            raise ValueError("table or query reference is required")
        if ref.query is not None:
            relation = query_table_sql(ref)
        elif ref.database:
            relation = f"`{ref.database}`.`{ref.table}`"
        else:
            relation = f"`{ref.table}`"
        return batched_in_scan(
            self.execute_arrow,
            relation,
            key_columns,
            keys,
            columns,
            quote=lambda column: f"`{column}`",
            batch_size=int(self.config.options.get("key_batch_size", 1_000)),
            literal=literal,
        )
