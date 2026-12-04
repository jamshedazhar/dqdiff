from collections.abc import Sequence

import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo, Partition
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase
from dqdiff.connectors.query import query_table_sql
from dqdiff.connectors.shared import batched_in_scan, load_extension


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def tsql_quote(identifier: str) -> str:
    return "[" + identifier.replace("]", "]]") + "]"


class MSSQLConnector(DuckDBCatalogBase):
    dialect_name = "tsql"

    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        super().__init__(connection, secrets)
        self.alias = str(self.config.options.get("alias", "mssql"))

    @property
    def default_schema(self) -> str | None:
        return self.config.options.get("schema", "dbo")

    @property
    def catalog_prefix(self) -> str | None:
        return None

    def _prepare(self, connection) -> None:
        load_extension(connection, "mssql")

    def connection_string(self) -> str:
        options = self.config.options
        if options.get("integrated_auth"):
            return (
                f"Server={options.get('server')};Database={options.get('database')};Integrated Security=yes;Encrypt=yes"
            )
        parts = [
            f"Server={options.get('server')}",
            f"Database={options.get('database')}",
            f"User Id={self.secrets.get('user') or options.get('user', '')}",
            f"Password={self.secrets.get('password', '')}",
        ]
        parts.append("Encrypt=yes" if options.get("encrypt", True) else "Encrypt=no")
        if options.get("trust_server_certificate", False):
            parts.append("TrustServerCertificate=yes")
        return ";".join(parts)

    def attach_sql(self) -> str:
        return f'ATTACH {literal(self.connection_string())} AS "{self.alias}" (TYPE mssql, READ_ONLY true)'

    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]:
        columns = super().get_columns(ref)
        normalized = []
        for column in columns:
            type_name = column.type_name
            upper = type_name.upper()
            if upper == "UTINYINT":
                type_name = "TINYINT"
            elif upper == "ROWVERSION":
                type_name = "BIGINT"
            normalized.append(ColumnInfo(column.name, type_name, column.nullable))
        return normalized

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        return []

    def estimate_rows(self, ref: SourceRef) -> int | None:
        return None

    def _scan_sql(self, sql: str) -> pa.RecordBatchReader:
        return self.connection.sql(f"SELECT * FROM mssql_scan({literal(self.alias)}, {literal(sql)})").to_arrow_reader(
            100_000
        )

    def execute_arrow(self, sql: str) -> pa.RecordBatchReader:
        return self._scan_sql(sql)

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
            table = query_table_sql(ref)
        else:
            if ref.table is None:
                raise ValueError("table reference is required")
            table_name = ref.table
            table = ".".join(tsql_quote(part) for part in ([ref.database] if ref.database else []) + [table_name])
        return batched_in_scan(
            self._scan_sql,
            table,
            key_columns,
            keys,
            columns,
            tsql_quote,
            int(self.config.options.get("key_batch_size", 1_000)),
            row_value_in=False,
        )
