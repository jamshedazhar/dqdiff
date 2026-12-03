import hashlib

import duckdb
import pytest

from dqdiff.connectors.base import ColumnInfo
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.errors import UnsupportedTypeError


def md5(value: str) -> str:
    return hashlib.md5(value.encode("utf-8")).hexdigest()


def execute(sql: str, values: str, columns: str):
    con = duckdb.connect()
    con.execute("SET TimeZone='UTC'")
    return con.execute(f"SELECT {sql} FROM (VALUES {values}) t({columns})").fetchall()


def test_row_hash_matches_reference():
    dialect = DuckDBDialect()
    columns = [ColumnInfo("id", "INTEGER"), ColumnInfo("name", "VARCHAR")]
    sql = dialect.row_hash(columns, None, "md5")

    value = execute(sql, "(1, 'abc')", "id, name")[0][0]

    expected = md5(md5("V|i64|1") + "|" + md5("V|str|abc"))
    assert value == expected
    assert len(value) == 32 and value == value.lower()


def test_null_is_distinct_from_literal_null_and_empty():
    dialect = DuckDBDialect()
    columns = [ColumnInfo("name", "VARCHAR")]
    sql = dialect.row_hash(columns, None, "md5")

    rows = execute(sql, "(NULL), ('null'), ('')", "name")

    assert len({row[0] for row in rows}) == 3


def test_type_tags_prevent_cross_type_collision():
    dialect = DuckDBDialect()

    int_hash = execute(
        dialect.row_hash([ColumnInfo("value", "INTEGER")], None, "md5"),
        "(1)",
        "value",
    )[0][0]
    str_hash = execute(
        dialect.row_hash([ColumnInfo("value", "VARCHAR")], None, "md5"),
        "('1')",
        "value",
    )[0][0]

    assert int_hash != str_hash


def test_decimal_scale_is_normalized():
    dialect = DuckDBDialect()
    columns = [ColumnInfo("amount", "DECIMAL(10,2)")]
    sql = dialect.row_hash(columns, None, "md5")

    first = execute(sql, "(1.20)", "amount")[0][0]
    second = execute(sql, "(1.2)", "amount")[0][0]

    assert first == second


def test_key_expression_length_prefixes_values():
    dialect = DuckDBDialect()
    columns = [ColumnInfo("a", "VARCHAR"), ColumnInfo("b", "VARCHAR")]
    sql = dialect.key_expr(columns)

    first = execute(sql, "('ab', 'c')", "a, b")[0][0]
    second = execute(sql, "('a', 'bc')", "a, b")[0][0]

    assert first != second


def test_segment_checksum_changes_with_row_hash():
    dialect = DuckDBDialect()
    row_hash = dialect.row_hash([ColumnInfo("id", "INTEGER")], None, "md5")
    checksum = dialect.segment_checksum(row_hash)
    assert checksum is not None

    first = execute(checksum, "(1), (2)", "id")[0][0]
    second = execute(checksum, "(1), (3)", "id")[0][0]

    assert first != second


def test_unsupported_type_fails_closed():
    dialect = DuckDBDialect()

    with pytest.raises(UnsupportedTypeError):
        dialect.row_hash([ColumnInfo("payload", "STRUCT(a INTEGER)")], None, "md5")
