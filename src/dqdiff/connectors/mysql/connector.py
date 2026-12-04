from collections.abc import Sequence

import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import Partition
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase
from dqdiff.connectors.mysql.dialect import MySQLDialect
from dqdiff.connectors.query import query_table_sql
from dqdiff.connectors.shared import batched_in_scan, load_extension


def quote(identifier: str) -> str:
    return "`" + identifier.replace("`", "``") + "`"


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class MySQLConnector(DuckDBCatalogBase):
    dialect_name = "mysql"

    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        super().__init__(connection, secrets)
        self.alias = str(self.config.options.get("alias", "mysql"))

    @property
    def default_schema(self) -> str | None:
        return self.config.options.get("database")

    @property
    def catalog_prefix(self) -> str | None:
        return None

    def _prepare(self, connection) -> None:
        load_extension(connection, "mysql")

    def connection_string(self) -> str:
        options = self.config.options
        if options.get("connection_string"):
            return str(options["connection_string"])
        parts = []
        for key, value in (
            ("host", options.get("host")),
            ("port", options.get("port")),
            ("user", self.secrets.get("user") or options.get("user")),
            ("password", self.secrets.get("password")),
            ("database", options.get("database")),
            ("ssl_mode", options.get("ssl_mode", "verify_identity")),
            ("ssl_ca", options.get("ssl_ca")),
            ("ssl_cert", options.get("ssl_cert")),
            ("ssl_key", options.get("ssl_key")),
        ):
            if value is not None:
                parts.append(f"{key}={value}")
        return " ".join(parts)

    def attach_sql(self) -> str:
        return f'ATTACH {literal(self.connection_string())} AS "{self.alias}" (TYPE mysql, READ_ONLY true)'

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        return []

    def estimate_rows(self, ref: SourceRef) -> int | None:
        return None

    def _scan_sql(self, sql: str) -> pa.RecordBatchReader:
        return self.connection.sql(f"SELECT * FROM mysql_query({literal(self.alias)}, {literal(sql)})").to_arrow_reader(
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
            schema = ref.database or self.config.options.get("database")
            parts = ([schema] if schema else []) + [ref.table]
            table = ".".join(quote(part) for part in parts)
        return batched_in_scan(
            self._scan_sql,
            table,
            key_columns,
            keys,
            columns,
            quote,
            int(self.config.options.get("key_batch_size", 1_000)),
            literal=MySQLDialect().literal,
        )
