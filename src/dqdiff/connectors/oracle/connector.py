import datetime as dt
from collections.abc import Sequence
from decimal import Decimal

import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition
from dqdiff.connectors.query import query_schema_sql, query_table_sql
from dqdiff.connectors.shared import batched_in_scan
from dqdiff.errors import DqdiffError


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
    if len(description) <= 1:  # type: ignore[arg-type]
        return "VARCHAR"
    import oracledb

    code = description[1]  # type: ignore[index]
    if code == oracledb.DB_TYPE_NUMBER:
        precision = description[4] if len(description) > 4 else None  # type: ignore[arg-type]
        scale = description[5] if len(description) > 5 else None  # type: ignore[arg-type]
        if precision:
            if not scale:
                if precision > 18:
                    return f"DECIMAL({precision},0)"
                if precision > 9:
                    return "BIGINT"
                return "INTEGER" if precision > 4 else "SMALLINT"
            return f"DECIMAL({precision},{scale})"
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
    if code in {
        getattr(oracledb, "DB_TYPE_BLOB", None),
        getattr(oracledb, "DB_TYPE_RAW", None),
    }:
        return "BLOB"
    return "VARCHAR"


def _arrow_type(data_type: str) -> pa.DataType:
    if data_type in {"BIGINT", "INTEGER", "SMALLINT"}:
        return pa.int64()
    if data_type.startswith("DECIMAL"):
        precision, scale = data_type[8:-1].split(",")
        return pa.decimal128(int(precision), int(scale))
    if data_type in {"NUMBER", "DOUBLE", "FLOAT", "BINARY_DOUBLE", "BINARY_FLOAT"}:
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

        dsn = self.config.options.get("dsn")
        if (
            self.config.options.get("require_tls", True)
            and dsn is not None
            and not str(dsn).lower().startswith("tcps")
        ):
            raise DqdiffError(
                "Oracle DSN must use TCPS; set require_tls: false for a local non-TLS database"
            )
        if hasattr(oracledb, "defaults"):
            oracledb.defaults.fetch_decimals = True
        self._client = oracledb.connect(
            user=self.secrets.get("user") or self.config.options.get("user"),
            password=self.secrets.get("password", ""),
            dsn=self.config.options.get("dsn"),
        )
        try:
            self._client.fetch_lobs = False
            self._client.fetch_decimals = True
            cursor = self._client.cursor()
            try:
                cursor.execute("ALTER SESSION SET TIME_ZONE = 'UTC'")
                cursor.execute("ALTER SESSION SET NLS_NUMERIC_CHARACTERS = '.,'")
            finally:
                cursor.close()
        except Exception:
            self._client.close()
            self._client = None
            raise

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
        names = [description[0].lower() for description in cursor.description or ()]
        described = bool(cursor.description) and all(
            len(description) > 1 for description in cursor.description
        )
        schema = (
            pa.schema(
                [
                    (description[0].lower(), _arrow_type(_description_type(description)))
                    for description in cursor.description or ()
                ]
            )
            if described
            else None
        )

        def convert(rows) -> pa.Table:
            records = []
            for row in rows:
                values = []
                for index, value in enumerate(row):
                    field = schema[index] if schema is not None else None
                    if (
                        field is not None
                        and isinstance(value, Decimal)
                        and pa.types.is_floating(field.type)
                    ):
                        value = float(value)
                    elif (
                        field is not None
                        and isinstance(value, float)
                        and pa.types.is_decimal(field.type)
                    ):
                        value = Decimal(str(value))
                    elif (
                        field is not None
                        and isinstance(value, Decimal)
                        and pa.types.is_integer(field.type)
                    ):
                        value = int(value)
                    values.append(value)
                records.append(dict(zip(names, values, strict=True)))
            return pa.Table.from_pylist(records, schema=schema)

        first_rows = cursor.fetchmany(self.fetch_size)
        first = convert(first_rows) if first_rows else None
        if schema is None:
            schema = (
                first.schema
                if first is not None
                else pa.schema([(name, pa.string()) for name in names])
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
            names = [self._owner(ref), ref.table.upper()]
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
