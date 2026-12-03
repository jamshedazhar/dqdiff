import os

import pyarrow as pa
import pytest

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.mysql.connector import MySQLConnector
from dqdiff.connectors.mysql.dialect import MySQLDialect
from tests.connectors.fakes import FakeDuckDBConnection


def connector(**options):
    return MySQLConnector(
        ConnectionConfig(
            type="mysql",
            options={"host": "db.example.com", "database": "sales", **options},
        ),
        {"user": "reader", "password": "secret"},
    )


def test_connector_declares_mysql_dialect():
    assert connector().dialect_name == "mysql"


def test_attach_sql_is_read_only():
    sql = connector().attach_sql()

    assert "TYPE mysql" in sql
    assert "READ_ONLY true" in sql
    assert "database=sales" in sql
    assert "host=db.example.com" in sql
    assert "ssl_mode=verify_identity" in sql


def test_execute_arrow_uses_mysql_query():
    instance = connector()
    connection = FakeDuckDBConnection()
    instance._connection = connection

    instance.execute_arrow("SELECT id FROM sales.orders").read_all()

    assert "mysql_query('mysql'" in connection.queries[0]
    assert "SELECT id FROM sales.orders" in connection.queries[0]


def test_scan_by_keys_batches_native_in_queries():
    instance = connector(key_batch_size=2)
    connection = FakeDuckDBConnection()
    instance._connection = connection

    reader = instance.scan_by_keys(
        SourceRef(connection="mysql", database="sales", table="orders"),
        ["id"],
        pa.table({"id": [1, 2, 3]}),
        ["name"],
    )

    reader.read_all()

    assert len(connection.queries) == 2
    assert "`sales`.`orders`" in connection.queries[0]
    assert "IN ((1), (2))" in connection.queries[0]


def test_dialect_uses_mysql_hash_and_checksum():
    dialect = MySQLDialect()
    sql = dialect.row_hash(
        [ColumnInfo("id", "BIGINT"), ColumnInfo("ts", "TIMESTAMP")],
        None,
        "md5",
    )

    assert "MD5(" in sql
    assert "DATE_FORMAT(" in sql
    assert "%H:%i:%s.%f" in sql
    assert "CONCAT_WS('|'," in sql
    assert "CONV(SUBSTR(" in dialect.segment_checksum("__hash")


@pytest.mark.live
@pytest.mark.skipif(not os.environ.get("DQDIFF_MYSQL_LIVE"), reason="requires MySQL")
def test_live_mysql_read():
    instance = MySQLConnector(
        ConnectionConfig(
            type="mysql",
            options={
                "host": os.environ["DQDIFF_MYSQL_HOST"],
                "database": os.environ["DQDIFF_MYSQL_DATABASE"],
            },
        ),
        {
            "user": os.environ["DQDIFF_MYSQL_USER"],
            "password": os.environ["DQDIFF_MYSQL_PASSWORD"],
        },
    )
    instance.connect()
    try:
        assert instance.execute_arrow("SELECT 1 AS value").read_all().num_rows == 1
    finally:
        instance.close()
