import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.maxcompute.dialect import MaxComputeDialect
from dqdiff.connectors.mssql.dialect import MSSQLDialect
from dqdiff.connectors.mysql.dialect import MySQLDialect
from dqdiff.connectors.oracle.dialect import OracleDialect
from dqdiff.connectors.paimon.dialect import PaimonDialect
from dqdiff.connectors.postgres.dialect import PostgresDialect
from dqdiff.dialects.duckdb import DuckDBDialect
from tests.hash_reference import row_hash

FIXTURE = json.loads(
    (Path(__file__).parent / "fixtures" / "hash_parity.json").read_text(encoding="utf-8")
)
CASES = FIXTURE["cases"]


def python_value(type_name: str, value: object) -> object:
    if value is None:
        return None
    if type_name.startswith("DECIMAL"):
        return Decimal(str(value))
    if type_name.startswith("TIMESTAMP"):
        return dt.datetime.fromisoformat(str(value))
    if type_name.startswith("BLOB"):
        return bytes.fromhex(str(value))
    return value


def duckdb_hash(case: dict, side: str) -> str:
    connection = duckdb.connect()
    try:
        definitions = ", ".join(
            f'"{column["name"]}" {column["type"]}' for column in case["columns"]
        )
        connection.execute(f"CREATE TABLE t ({definitions})")
        placeholders = ", ".join("?" for _ in case["columns"])
        values = [
            python_value(column["type"], case[side][column["name"]]) for column in case["columns"]
        ]
        connection.execute(f"INSERT INTO t VALUES ({placeholders})", values)
        columns = [ColumnInfo(column["name"], column["type"]) for column in case["columns"]]
        sql = DuckDBDialect().row_hash(columns, None, "md5")
        return connection.execute(f"SELECT {sql} AS h FROM t").fetchone()[0]
    finally:
        connection.close()


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_duckdb_matches_reference_hash(case):
    left = duckdb_hash(case, "left")
    right = duckdb_hash(case, "right")

    assert left == case["left_hash"]
    assert right == case["right_hash"]
    assert (left == right) == case["equal"]


def test_type_tags_prevent_cross_type_collisions():
    hashes = {case["name"]: case["left_hash"] for case in CASES}

    assert hashes["type_tag_string"] != hashes["type_tag_integer"]


DIALECTS = [
    DuckDBDialect(),
    MaxComputeDialect(),
    PaimonDialect(),
    MSSQLDialect(),
    OracleDialect(),
    PostgresDialect(),
    MySQLDialect(),
]
TYPES = [
    ("str", "VARCHAR"),
    ("i64", "BIGINT"),
    ("f64", "DOUBLE"),
    ("date", "DATE"),
    ("ts", "TIMESTAMP"),
    ("bool", "BOOLEAN"),
    ("bin", "BLOB"),
    ("dec", "DECIMAL(10,2)"),
]


@pytest.mark.parametrize("dialect", DIALECTS, ids=[dialect.name for dialect in DIALECTS])
def test_dialect_template_contains_every_type_tag(dialect):
    columns = [ColumnInfo(f"c{index}", type_name) for index, (_, type_name) in enumerate(TYPES)]
    sql = dialect.row_hash(columns, None, "md5")

    for tag, _ in TYPES:
        assert f"N|{tag}" in sql
        assert f"V|{tag}|" in sql


def test_reference_fixture_is_consistent():
    for case in CASES:
        assert row_hash(case["columns"], case["left"]) == case["left_hash"]
