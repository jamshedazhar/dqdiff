import datetime as dt
from collections.abc import Sequence

import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition
from dqdiff.connectors.query import query_schema_sql, query_table_sql
from dqdiff.connectors.shared import batched_in_scan


def quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, dt.datetime):
        return "TIMESTAMP '" + value.isoformat(sep=" ") + "'"
    if isinstance(value, dt.date):
        return "DATE '" + value.isoformat() + "'"
    return "'" + str(value).replace("'", "''") + "'"


def _description_type(description: object) -> str:
    import oracledb

    code = description[1]  # type: ignore[index]
    if code == oracledb.DB_TYPE_NUMBER:
        return "NUMBER"
    if code == oracledb.DB_TYPE_DATE:
        return "DATE"
    if code in {
        getattr(oracledb, "DB_TYPE_TIMESTAMP", None),
        getattr(oracledb, "DB_TYPE_TIMESTAMP_TZ", None),
        getattr(oracledb, "DB_TYPE_TIMESTAMP_LTZ", None),
    }:
        return "TIMESTAMP"
    if code == oracledb.DB_TYPE_BINARY_DOUBLE:
        return "BINARY_DOUBLE"
    if code == oracledb.DB_TYPE_BINARY_FLOAT:
        return "BINARY_FLOAT"
    if code == oracledb.DB_TYPE_BLOB:
        return "BLOB"
    return "VARCHAR"


def _arrow_type(data_type: str) -> pa.DataType:
    if data_type in {"BIGINT", "INTEGER", "SMALLINT"}:
        return pa.int64()
    if (
        data_type == "NUMBER"
        or data_type.startswith("DECIMAL")
        or data_type
        in {
            "DOUBLE",
            "FLOAT",
        }
    ):
        return pa.float64()
    if data_type in {"DATE", "TIMESTAMP"}:
        return pa.timestamp("us")
    if data_type == "BLOB":
        return pa.binary()
    return pa.string()


def oracle_type(data_type: str, precision: int | None, scale: int | None) -> str:
    base = data_type.upper()
    if base == "NUMBER":
        if precision is None:
            return "DOUBLE"
        if not scale:
            if precision > 18:
                return f"DECIMAL({precision},0)"
            if precision > 9:
                return "BIGINT"
            return "INTEGER" if precision > 4 else "SMALLINT"
        return f"DECIMAL({precision},{scale})"
    if base == "DATE":
        return "TIMESTAMP"
    if base in {"CHAR", "NCHAR", "VARCHAR2", "NVARCHAR2", "CLOB", "NCLOB", "ROWID", "UROWID"}:
        return "VARCHAR"
    if base in {"RAW", "LONG RAW", "BLOB"}:
        return "BLOB"
    if base == "FLOAT":
        return "DOUBLE"
    if base == "BINARY_FLOAT":
        return "FLOAT"
    if base == "BINARY_DOUBLE":
        return "DOUBLE"
    if base.startswith("TIMESTAMP"):
        return "TIMESTAMP"
    return base


class OracleConnector(Connector):
    dialect_name = "oracle"

    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        self.config = connection
        self.secrets = secrets
        self._client = None
        self.fetch_size = int(self.config.options.get("fetch_size", 10_000))

    def connect(self) -> None:
        import oracledb

        self._client = oracledb.connect(
            user=self.secrets.get("user") or self.config.options.get("user"),
            password=self.secrets.get("password", ""),
            dsn=self.config.options.get("dsn"),
        )
        self._client.fetch_lobs = False
        cursor = self._client.cursor()
        try:
            cursor.execute("ALTER SESSION SET TIME_ZONE = 'UTC'")
            cursor.execute("ALTER SESSION SET NLS_NUMERIC_CHARACTERS = '.,'")
            cursor.execute("SET TRANSACTION READ ONLY")
        finally:
            cursor.close()

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def _owner(self, ref: SourceRef) -> str:
        owner = ref.database or self.config.options.get("schema") or self.secrets.get("user", "")
        return str(owner).upper()

    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]:
        if self._client is None:
            raise RuntimeError("connector is not connected")
        if ref.query is not None:
            cursor = self._client.cursor()
            try:
                cursor.execute(query_schema_sql(ref, as_keyword=False))
                return [
                    ColumnInfo(
                        description[0].lower(),
                        _description_type(description),
                        True,
                        physical_name=description[0],
                    )
                    for description in cursor.description or ()
                ]
            finally:
                cursor.close()
        cursor = self._client.cursor()
        try:
            cursor.execute(
                """
                SELECT column_name, data_type, data_precision, data_scale, nullable
                FROM all_tab_columns
                WHERE owner = :owner AND table_name = :table_name
                ORDER BY column_id
                """,
                owner=self._owner(ref),
                table_name=(ref.table or "").split(".")[-1].upper(),
            )
            rows = cursor.fetchall()
        finally:
            cursor.close()
        return [
            ColumnInfo(
                name.lower(),
                oracle_type(data_type, precision, scale),
                nullable == "Y",
                physical_name=name,
            )
            for name, data_type, precision, scale, nullable in rows
        ]

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        return []

    def estimate_rows(self, ref: SourceRef) -> int | None:
        return None

    def execute_arrow(self, sql: str) -> pa.RecordBatchReader:
        if self._client is None:
            raise RuntimeError("connector is not connected")
        cursor = self._client.cursor()
        cursor.execute(sql)
        names = [description[0] for description in cursor.description or ()]

        def convert(rows) -> pa.Table:
            return pa.Table.from_pylist([dict(zip(names, row, strict=True)) for row in rows])

        first_rows = cursor.fetchmany(self.fetch_size)
        first = convert(first_rows) if first_rows else None
        schema = (
            first.schema
            if first is not None
            else pa.schema(
                [
                    (description[0], _arrow_type(_description_type(description)))
                    for description in cursor.description or ()
                ]
            )
        )

        def batches():
            try:
                if first is not None:
                    yield from first.to_batches()
                while rows := cursor.fetchmany(self.fetch_size):
                    yield from convert(rows).to_batches()
            finally:
                cursor.close()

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
            table = query_table_sql(ref, as_keyword=False)
        else:
            table_name = ref.table
            if not self.config.options.get("case_sensitive"):
                table_name = table_name.upper()
            names = [self._owner(ref), table_name]
            table = ".".join(quote(name) for name in names)
        return batched_in_scan(
            self.execute_arrow,
            table,
            key_columns,
            keys,
            columns,
            quote,
            int(self.config.options.get("key_batch_size", 1_000)),
            literal=literal,
        )
