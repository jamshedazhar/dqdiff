import datetime as dt

import duckdb
import pytest

from dqdiff.config.models import ConnectionConfig, RuntimeConfig, SourceRef, TableMapping
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase
from dqdiff.connectors.oracle.dialect import OracleDialect
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.engine.plan import ComparisonPlan
from dqdiff.schema.normalize import normalize_columns, normalize_type
from tests.hash_reference import row_hash


def table() -> TableMapping:
    return TableMapping(
        name="t",
        source=SourceRef(connection="src", table="t"),
        destination=SourceRef(connection="dst", table="t"),
        key=["id"],
    )


def columns(type_name: str):
    return normalize_columns([ColumnInfo("id", "BIGINT"), ColumnInfo("value", type_name)])


def hash_rows(rows: str, column_type: str) -> list[str]:
    connection = duckdb.connect()
    try:
        connection.execute("SET TimeZone='UTC'")
        connection.execute(f"CREATE TABLE t (value {column_type})")
        connection.execute(f"INSERT INTO t VALUES {rows}")
        columns = [ColumnInfo("value", column_type)]
        sql = DuckDBDialect().row_hash(columns, None, "md5")
        return [row[0] for row in connection.execute(f"SELECT {sql} FROM t").fetchall()]
    finally:
        connection.close()


def test_plan_aligns_decimal_scale_for_both_sides():
    plan = ComparisonPlan.build(
        table(),
        columns("DECIMAL(10,2)"),
        columns("DECIMAL(12,4)"),
    )

    value = next(column for column in plan.source_active if column.name == "value")
    other = next(column for column in plan.destination_active if column.name == "value")
    assert value.type_name == "DECIMAL(38,4)"
    assert other.type_name == "DECIMAL(38,4)"


def test_aligned_decimal_hashes_trailing_zeros_identically():
    plan = ComparisonPlan.build(
        table(),
        columns("DECIMAL(10,2)"),
        columns("DECIMAL(12,4)"),
    )
    connection = duckdb.connect()
    try:
        connection.execute("CREATE TABLE src(id BIGINT, value DECIMAL(10,2))")
        connection.execute("INSERT INTO src VALUES (1, 1.2)")
        connection.execute("CREATE TABLE dst(id BIGINT, value DECIMAL(12,4))")
        connection.execute("INSERT INTO dst VALUES (1, 1.2000)")
        left_sql = DuckDBDialect().row_hash(plan.source_active, ["id"], "md5")
        right_sql = DuckDBDialect().row_hash(plan.destination_active, ["id"], "md5")
        left = connection.execute(f"SELECT {left_sql} FROM src").fetchone()[0]
        right = connection.execute(f"SELECT {right_sql} FROM dst").fetchone()[0]
    finally:
        connection.close()

    assert left == right


@pytest.mark.parametrize(
    "value",
    [0.1, 1e20, 1e-15, 1.0000000000000004, 1.2345678901234567, 123456789.12345679],
)
def test_float_hash_matches_reference(value):
    columns = [{"name": "value", "type": "DOUBLE"}]
    expected = row_hash(columns, {"value": value})
    assert hash_rows(f"({value!r})", "DOUBLE")[0] == expected


def test_negative_zero_hashes_like_zero():
    assert hash_rows("(-0.0), (0.0)", "DOUBLE")[0] == hash_rows("(0.0)", "DOUBLE")[0]


def test_binary_hash_uses_uppercase_hex():
    sql = DuckDBDialect().row_hash([ColumnInfo("v", "BLOB")], None, "md5")

    assert "upper(hex(" in sql


def test_oracle_key_expression_avoids_duckdb_concat():
    sql = OracleDialect().key_expr([ColumnInfo("a", "VARCHAR"), ColumnInfo("b", "DATE"), ColumnInfo("c", "VARCHAR")])

    assert " || " in sql
    assert "concat(" not in sql.lower()
    assert "TO_CHAR(" in sql
    assert "N|date" in sql


def test_key_literals_are_typed_and_null_safe():
    dialect = DuckDBDialect()

    assert dialect.literal(None) == "NULL"
    assert dialect.literal(dt.date(2026, 12, 3)) == "'2026-12-03'"
    assert dialect.literal(dt.datetime(2026, 12, 3, 1, 2, 3)) == "'2026-12-03 01:02:03'"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("CHAR(10)", "VARCHAR"),
        ("character varying(20)", "VARCHAR"),
        ("LARGE_STRING", "VARCHAR"),
        ("LARGE_BINARY", "BLOB"),
        ("MSSQL_NVARCHAR(100)", "VARCHAR"),
        ("MSSQL_DATETIME2", "TIMESTAMP"),
        ("DATE32", "DATE"),
        ("date32[day]", "DATE"),
        ("date64[ms]", "DATE"),
        ("DECIMAL128(10, 2)", "DECIMAL(10,2)"),
    ],
)
def test_type_aliases_are_logical(raw, expected):
    assert normalize_type(raw) == expected


def test_default_hash_version_is_two():
    assert RuntimeConfig().hash_version == 2


class SessionFixture(DuckDBCatalogBase):
    def _prepare(self, connection: duckdb.DuckDBPyConnection) -> None:
        connection.execute("CREATE TABLE t(id INTEGER)")

    def attach_sql(self) -> str:
        return ""


def test_connector_sessions_use_utc():
    connector = SessionFixture(ConnectionConfig(type="fake"), {})
    connector.connect()
    try:
        assert connector.connection.execute("SELECT current_setting('TimeZone')").fetchone()[0] == ("UTC")
    finally:
        connector.close()
