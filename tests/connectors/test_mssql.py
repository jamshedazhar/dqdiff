import os

import pyarrow as pa
import pytest

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase
from dqdiff.connectors.mssql.connector import MSSQLConnector
from dqdiff.connectors.mssql.dialect import MSSQLDialect
from tests.connectors.fakes import FakeDuckDBConnection


def connector(**options):
    return MSSQLConnector(
        ConnectionConfig(
            type="mssql",
            options={"server": "db.example.com", "database": "sales", **options},
        ),
        {"user": "reader", "password": "secret"},
    )


def test_connector_declares_tsql_dialect():
    assert connector().dialect_name == "tsql"


def test_attach_sql_is_read_only():
    sql = connector().attach_sql()

    assert "TYPE mssql" in sql
    assert "READ_ONLY true" in sql
    assert "Server=db.example.com" in sql
    assert "Database=sales" in sql


def test_rowversion_maps_to_bigint(monkeypatch):
    monkeypatch.setattr(
        DuckDBCatalogBase,
        "get_columns",
        lambda self, ref: [ColumnInfo("rv", "ROWVERSION")],
    )

    columns = connector().get_columns(SourceRef(connection="mssql", table="orders"))

    assert columns[0].type_name == "BIGINT"


def test_utinyint_maps_to_tinyint(monkeypatch):
    monkeypatch.setattr(
        DuckDBCatalogBase,
        "get_columns",
        lambda self, ref: [
            ColumnInfo("tiny", "UTINYINT"),
            ColumnInfo("rv", "ROWVERSION"),
            ColumnInfo("created", "DATETIME2"),
        ],
    )

    columns = connector().get_columns(SourceRef(connection="mssql", table="orders"))

    assert [column.type_name for column in columns] == ["TINYINT", "BIGINT", "DATETIME2"]


def test_datetime2_is_not_rowversion(monkeypatch):
    monkeypatch.setattr(
        DuckDBCatalogBase,
        "get_columns",
        lambda self, ref: [ColumnInfo("created", "DATETIME2")],
    )

    columns = connector().get_columns(SourceRef(connection="mssql", table="orders"))

    assert columns[0].type_name == "DATETIME2"


def test_execute_arrow_uses_mssql_scan():
    instance = connector()
    connection = FakeDuckDBConnection()
    instance._connection = connection

    instance.execute_arrow("SELECT [id] FROM [orders]").read_all()

    assert "mssql_scan('mssql'" in connection.queries[0]
    assert "SELECT [id] FROM [orders]" in connection.queries[0]


def test_scan_by_keys_batches_native_in_queries():
    instance = connector(key_batch_size=2)
    connection = FakeDuckDBConnection()
    instance._connection = connection

    reader = instance.scan_by_keys(
        SourceRef(connection="mssql", database="dbo", table="orders"),
        ["id"],
        pa.table({"id": [1, 2, 3]}),
        ["name"],
    )

    reader.read_all()

    assert len(connection.queries) == 2
    assert "[dbo].[orders]" in connection.queries[0]
    assert "IN ((1), (2))" in connection.queries[0]


def test_scan_by_keys_uses_boolean_predicates_for_composite_keys():
    instance = connector(key_batch_size=2)
    connection = FakeDuckDBConnection()
    instance._connection = connection

    reader = instance.scan_by_keys(
        SourceRef(connection="mssql", database="dbo", table="orders"),
        ["id", "part"],
        pa.table({"id": [1], "part": ["A"]}),
        ["name"],
    )

    reader.read_all()

    assert "([id], [part]) IN" not in connection.queries[0]
    assert "([id] = 1 AND [part] = ''A'')" in connection.queries[0]


def test_dialect_applies_utf8_collation_before_varchar_conversion():
    sql = MSSQLDialect().row_hash([ColumnInfo("name", "VARCHAR")], None, "md5")

    assert "CONVERT(VARCHAR(MAX), [name] COLLATE Latin1_General_100_CI_AS_SC_UTF8)" in sql
    assert "CONVERT(VARCHAR(MAX), [name]) COLLATE" not in sql


def test_dialect_compares_bit_explicitly():
    sql = MSSQLDialect().row_hash([ColumnInfo("flag", "BOOLEAN")], None, "md5")

    assert "CASE WHEN [flag] = 1 THEN '1' ELSE '0' END" in sql


def test_dialect_uses_hashbytes_and_utf8_varchar():
    sql = MSSQLDialect().row_hash(
        [ColumnInfo("rv", "BIGINT"), ColumnInfo("name", "VARCHAR")],
        None,
        "md5",
    )

    assert "HASHBYTES('MD5'" in sql
    assert "CONVERT(VARCHAR(32)" in sql
    assert "LOWER(" in sql
    assert "Latin1_General_100_CI_AS_SC_UTF8" in sql
    assert "CONVERT(VARCHAR(40), CAST([rv] AS BIGINT))" in sql


@pytest.mark.live
@pytest.mark.skipif(not os.environ.get("DQDIFF_MSSQL_LIVE"), reason="requires SQL Server")
def test_live_mssql_read():
    instance = MSSQLConnector(
        ConnectionConfig(
            type="mssql",
            options={
                "server": os.environ["DQDIFF_MSSQL_SERVER"],
                "database": os.environ["DQDIFF_MSSQL_DATABASE"],
            },
        ),
        {
            "user": os.environ["DQDIFF_MSSQL_USER"],
            "password": os.environ["DQDIFF_MSSQL_PASSWORD"],
        },
    )
    instance.connect()
    try:
        assert instance.execute_arrow("SELECT 1 AS value").read_all().num_rows == 1
    finally:
        instance.close()
