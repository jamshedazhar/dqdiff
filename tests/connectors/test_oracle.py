import datetime as dt
import os
import sys
import types

import pyarrow as pa
import pytest

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.oracle.connector import OracleConnector, oracle_type
from dqdiff.connectors.oracle.dialect import OracleDialect
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.errors import ConnectorNotInstalledError


class FakeCursor:
    def __init__(self, description=None, rows=(), batches=()):
        self.description = description
        self.rows = list(rows)
        self.batches = list(batches)
        self.queries = []
        self.bind = {}
        self.closed = False

    def execute(self, sql, **kwargs):
        self.queries.append(sql)
        self.bind = kwargs

    def fetchall(self):
        return self.rows

    def fetchmany(self, size):
        return self.batches.pop(0) if self.batches else []

    def close(self):
        self.closed = True


class FakeClient:
    def __init__(self, cursor):
        self._cursor = cursor
        self.closed = False

    def cursor(self):
        return self._cursor

    def close(self):
        self.closed = True


def connector(**options):
    return OracleConnector(
        ConnectionConfig(
            type="oracle", options={"dsn": "db/sales", "require_tls": False, **options}
        ),
        {"user": "reader", "password": "secret"},
    )


def test_connect_sets_utc_and_nls(monkeypatch):
    cursor = FakeCursor()
    client = FakeClient(cursor)
    module = types.ModuleType("oracledb")
    module.connect = lambda **kwargs: client
    monkeypatch.setitem(sys.modules, "oracledb", module)

    instance = connector()
    instance.connect()

    assert "ALTER SESSION SET TIME_ZONE = 'UTC'" in cursor.queries
    assert "ALTER SESSION SET NLS_NUMERIC_CHARACTERS = '.,'" in cursor.queries
    assert instance._client is client


def test_connect_disables_lob_objects(monkeypatch):
    cursor = FakeCursor()
    client = FakeClient(cursor)
    module = types.ModuleType("oracledb")
    module.connect = lambda **kwargs: client
    monkeypatch.setitem(sys.modules, "oracledb", module)

    connector().connect()

    assert client.fetch_lobs is False


def test_large_number_precision_is_not_bigint():
    assert oracle_type("NUMBER", 38, 0) == "DECIMAL(38,0)"
    assert oracle_type("NUMBER", 18, 0) == "BIGINT"


def test_empty_oracle_result_keeps_typed_schema(monkeypatch):
    module = types.ModuleType("oracledb")
    module.DB_TYPE_NUMBER = 1
    module.DB_TYPE_DATE = 2
    module.DB_TYPE_BINARY_DOUBLE = 3
    module.DB_TYPE_BINARY_FLOAT = 4
    module.DB_TYPE_BLOB = 5
    monkeypatch.setitem(sys.modules, "oracledb", module)
    cursor = FakeCursor(description=[("ID", 1), ("NAME", 99)])
    instance = connector()
    instance._client = FakeClient(cursor)

    schema = instance.execute_arrow("SELECT id, name FROM orders").schema

    assert [field.name for field in schema] == ["id", "name"]
    assert schema.field("id").type == pa.float64()
    assert schema.field("name").type == pa.string()


def test_get_columns_maps_oracle_types():
    cursor = FakeCursor(
        rows=[
            ("ID", "NUMBER", 10, 0, "N"),
            ("AMT", "NUMBER", 12, 2, "Y"),
            ("NAME", "VARCHAR2", None, None, "Y"),
            ("CREATED", "DATE", None, None, "N"),
        ]
    )
    instance = connector(schema="SALES")
    instance._client = FakeClient(cursor)

    columns = instance.get_columns(SourceRef(connection="oracle", table="ORDERS"))

    assert [column.type_name for column in columns] == [
        "BIGINT",
        "DECIMAL(12,2)",
        "VARCHAR",
        "TIMESTAMP",
    ]
    assert [column.name for column in columns] == ["id", "amt", "name", "created"]
    assert [column.physical for column in columns] == ["ID", "AMT", "NAME", "CREATED"]
    assert cursor.bind == {"owner": "SALES", "table_name": "ORDERS"}


def test_execute_arrow_batches_rows():
    cursor = FakeCursor(
        description=[("ID",), ("NAME",)],
        batches=[[(1, "a"), (2, "b")], [(3, "c")]],
    )
    instance = connector()
    instance._client = FakeClient(cursor)

    table = instance.execute_arrow("SELECT id, name FROM orders").read_all()

    assert table.to_pylist() == [
        {"id": 1, "name": "a"},
        {"id": 2, "name": "b"},
        {"id": 3, "name": "c"},
    ]


def test_scan_by_keys_batches_in_queries(monkeypatch):
    instance = connector(key_batch_size=2)
    captured = []

    def fake_execute(sql):
        captured.append(sql)
        return pa.table({"NAME": []}).to_reader()

    monkeypatch.setattr(instance, "execute_arrow", fake_execute)
    reader = instance.scan_by_keys(
        SourceRef(connection="oracle", database="SALES", table="ORDERS"),
        ["ID", "DT"],
        pa.table(
            {
                "ID": [1, 2, 3],
                "DT": [dt.date(2026, 12, 1)] * 3,
            }
        ),
        ["NAME"],
    )
    reader.read_all()

    assert len(captured) == 2
    assert '"SALES"."ORDERS"' in captured[0]
    assert "DATE '2026-12-01'" in captured[0]
    assert "IN ((1, DATE '2026-12-01'), (2, DATE '2026-12-01'))" in captured[0]


def test_oracle_table_names_are_upper_cased():
    from dqdiff.config.models import SourceRef
    from dqdiff.queries.generator import QueryGenerator

    sql = QueryGenerator().relation_sql(
        SourceRef(connection="oracle", database="sales", table="orders"),
        OracleDialect(),
    )

    assert sql == '"SALES"."ORDERS"'


def test_dialect_uses_standard_hash_and_to_char():
    sql = OracleDialect().row_hash(
        [ColumnInfo("id", "BIGINT"), ColumnInfo("ts", "TIMESTAMP")],
        None,
        "md5",
    )

    assert "STANDARD_HASH(" in sql
    assert "RAWTOHEX(" in sql
    assert "TO_CHAR(" in sql
    assert "FF6" in sql
    assert "strftime(" not in sql


def test_missing_oracledb_reports_extra(monkeypatch):
    monkeypatch.setitem(sys.modules, "oracledb", None)
    registry = ConnectorRegistry()
    registry.register("oracle", lambda connection, secrets: OracleConnector(connection, secrets))

    with pytest.raises(ConnectorNotInstalledError, match=r"dqdiff\[oracle\]"):
        registry.open(connector().config, {})


@pytest.mark.live
@pytest.mark.skipif(not os.environ.get("DQDIFF_ORACLE_LIVE"), reason="requires Oracle")
def test_live_oracle_read():
    instance = OracleConnector(
        ConnectionConfig(type="oracle", options={"dsn": os.environ["DQDIFF_ORACLE_DSN"]}),
        {
            "user": os.environ["DQDIFF_ORACLE_USER"],
            "password": os.environ["DQDIFF_ORACLE_PASSWORD"],
        },
    )
    instance.connect()
    try:
        assert instance.execute_arrow("SELECT 1 AS value FROM dual").read_all().num_rows == 1
    finally:
        instance.close()
