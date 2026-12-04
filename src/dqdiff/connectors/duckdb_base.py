from abc import abstractmethod
from collections.abc import Sequence

import duckdb
import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition
from dqdiff.connectors.query import columns_from_query


def quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


class DuckDBCatalogBase(Connector):
    dialect_name = "duckdb"
    default_alias: str | None = None
    schema_from_arrow = False

    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        self.config = connection
        self.secrets = secrets
        self._connection: duckdb.DuckDBPyConnection | None = None

    @property
    def connection(self) -> duckdb.DuckDBPyConnection:
        if self._connection is None:
            raise RuntimeError("connector is not connected")
        return self._connection

    @property
    def catalog_alias(self) -> str | None:
        return self.config.options.get("alias", self.default_alias)

    @property
    def default_schema(self) -> str | None:
        return self.config.options.get("schema")

    @property
    def catalog_prefix(self) -> str | None:
        return self.catalog_alias

    def connect(self) -> None:
        self._connection = duckdb.connect()
        try:
            self._connection.execute("SET TimeZone='UTC'")
            self._prepare(self.connection)
            attach = self.attach_sql()
            if attach:
                self.connection.execute(attach)
        except Exception:
            self._connection.close()
            self._connection = None
            raise

    def _prepare(self, connection: duckdb.DuckDBPyConnection) -> None:
        pass

    @abstractmethod
    def attach_sql(self) -> str: ...

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def _relation(self, ref: SourceRef) -> str:
        if ref.query is not None:
            return f"({ref.query})"
        if ref.table is None:
            raise ValueError("table or query reference is required")
        parts = (
            ([self.catalog_prefix] if self.catalog_prefix else [])
            + (
                [ref.database or self.default_schema]
                if (ref.database or self.default_schema)
                else []
            )
            + [ref.table]
        )
        return ".".join(quote(part) for part in parts)

    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]:
        if ref.query is not None:
            return columns_from_query(self, ref)
        if self.schema_from_arrow:
            table = self.execute_arrow(f"SELECT * FROM {self._relation(ref)} LIMIT 0").read_all()
            return [
                ColumnInfo(field.name, str(field.type), field.nullable) for field in table.schema
            ]
        if ref.table is None:
            raise ValueError("table reference is required")
        query = """
            SELECT column_name, data_type, is_nullable
            FROM duckdb_columns()
            WHERE table_name = ?
        """
        params = [ref.table]
        schema = ref.database or self.default_schema
        if schema:
            query += " AND schema_name = ?"
            params.append(schema)
        if self.catalog_alias:
            query += " AND database_name = ?"
            params.append(self.catalog_alias)
        rows = self.connection.execute(query + " ORDER BY column_index", params).fetchall()
        return [ColumnInfo(name, type_name, bool(nullable)) for name, type_name, nullable in rows]

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        return []

    def estimate_rows(self, ref: SourceRef) -> int | None:
        return None

    @property
    def arrow_batch_size(self) -> int:
        return int(self.config.options.get("arrow_batch_size", 100_000))

    def execute_arrow(self, sql: str) -> pa.RecordBatchReader:
        return self.connection.sql(sql).to_arrow_reader(self.arrow_batch_size)

    def scan_by_keys(
        self,
        ref: SourceRef,
        key_columns: Sequence[str],
        keys: pa.Table,
        columns: Sequence[str],
    ) -> pa.RecordBatchReader:
        if ref.table is None and ref.query is None:
            raise ValueError("table or query reference is required")
        self.connection.register("keys", keys)
        relation = self._relation(ref)
        projection = ", ".join(f"data.{quote(column)}" for column in columns) or "data.*"
        join = " AND ".join(
            f"data.{quote(column)} IS NOT DISTINCT FROM keys.{quote(column)}"
            for column in key_columns
        )
        return self.connection.sql(
            f"SELECT {projection} FROM {relation} data JOIN keys ON {join}"
        ).to_arrow_reader(self.arrow_batch_size)
