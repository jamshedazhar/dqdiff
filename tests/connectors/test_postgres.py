import os

import pyarrow as pa
import pytest

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.postgres.connector import PostgresConnector
from dqdiff.connectors.postgres.dialect import PostgresDialect
from tests.connectors.fakes import FakeDuckDBConnection


def connector(**options):
    return PostgresConnector(
        ConnectionConfig(
            type="postgres",
            options={"host": "db.example.com", "database": "sales", **options},
        ),
        {"user": "reader", "password": "secret"},
    )


def test_connector_declares_postgres_dialect():
    assert connector().dialect_name == "postgres"


def test_attach_sql_is_read_only():
    sql = connector().attach_sql()

    assert "TYPE postgres" in sql
    assert "READ_ONLY true" in sql
    assert "dbname=sales" in sql
    assert "host=db.example.com" in sql
    assert "sslmode=verify-full" in sql


def test_execute_arrow_uses_postgres_query():
    instance = connector()
    connection = FakeDuckDBConnection()
    instance._connection = connection

    instance.execute_arrow("SELECT id FROM public.orders").read_all()

    assert "postgres_query('postgres'" in connection.queries[0]
    assert "SELECT id FROM public.orders" in connection.queries[0]


def test_scan_by_keys_batches_native_in_queries():
    instance = connector(key_batch_size=2)
    connection = FakeDuckDBConnection()
    instance._connection = connection

    reader = instance.scan_by_keys(
        SourceRef(connection="postgres", database="public", table="orders"),
        ["id"],
        pa.table({"id": [1, 2, 3]}),
        ["name"],
    )

    reader.read_all()

    assert len(connection.queries) == 2
    assert '"public"."orders"' in connection.queries[0]
    assert "IN ((1), (2))" in connection.queries[0]


def test_dialect_uses_postgres_hash_and_checksum():
    dialect = PostgresDialect()
    sql = dialect.row_hash(
        [ColumnInfo("id", "BIGINT"), ColumnInfo("ts", "TIMESTAMP")],
        None,
        "md5",
    )

    assert "md5(" in sql
    assert "to_char(" in sql
    assert "SS.US" in sql
    assert "::bit(36)::bigint" in dialect.segment_checksum("__hash")


@pytest.mark.live
@pytest.mark.skipif(not os.environ.get("DQDIFF_POSTGRES_LIVE"), reason="requires Postgres")
def test_live_postgres_read():
    instance = PostgresConnector(
        ConnectionConfig(
            type="postgres",
            options={
                "host": os.environ["DQDIFF_POSTGRES_HOST"],
                "database": os.environ["DQDIFF_POSTGRES_DATABASE"],
            },
        ),
        {
            "user": os.environ["DQDIFF_POSTGRES_USER"],
            "password": os.environ["DQDIFF_POSTGRES_PASSWORD"],
        },
    )
    instance.connect()
    try:
        assert instance.execute_arrow("SELECT 1 AS value").read_all().num_rows == 1
    finally:
        instance.close()
