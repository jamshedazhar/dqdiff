from collections.abc import Sequence
from pathlib import Path

import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import Partition
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase, quote
from dqdiff.connectors.query import query_table_sql
from dqdiff.connectors.shared import batched_in_scan, load_extension


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class PostgresConnector(DuckDBCatalogBase):
    dialect_name = "postgres"

    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        super().__init__(connection, secrets)
        self.alias = str(self.config.options.get("alias", "postgres"))

    @property
    def default_schema(self) -> str | None:
        return self.config.options.get("schema", "public")

    @property
    def catalog_prefix(self) -> str | None:
        return None

    def _prepare(self, connection) -> None:
        load_extension(connection, "postgres")

    def connection_string(self) -> str:
        options = self.config.options
        if options.get("connection_string"):
            return str(options["connection_string"])
        parts = []
        for key, value in (
            ("host", options.get("host")),
            ("port", options.get("port")),
            ("dbname", options.get("database")),
            ("user", self.secrets.get("user") or options.get("user")),
            ("password", self.secrets.get("password")),
            ("sslmode", options.get("sslmode", "verify-full")),
            ("sslrootcert", options.get("sslrootcert")),
            ("sslcert", options.get("sslcert")),
            ("sslkey", options.get("sslkey")),
            ("options", options.get("options", "-c timezone=UTC")),
        ):
            if value is not None:
                if key in {"sslrootcert", "sslcert", "sslkey"}:
                    rendered = Path(str(value)).as_posix()
                elif key == "options":
                    rendered = f"'{value}'"
                else:
                    rendered = value
                parts.append(f"{key}={rendered}")
        return " ".join(parts)

    def attach_sql(self) -> str:
        return f'ATTACH {literal(self.connection_string())} AS "{self.alias}" (TYPE postgres, READ_ONLY true)'

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        return []

    def estimate_rows(self, ref: SourceRef) -> int | None:
        return None

    def _scan_sql(self, sql: str) -> pa.RecordBatchReader:
        return self.connection.sql(
            f"SELECT * FROM postgres_query({literal(self.alias)}, {literal(sql)})"
        ).to_arrow_reader(100_000)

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
            schema = ref.database or self.config.options.get("schema")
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
        )
