import os

import duckdb
import pyarrow as pa
import pytest

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase
from dqdiff.connectors.glue_hive.connector import GlueHiveConnector
from dqdiff.connectors.glue_iceberg.connector import GlueIcebergConnector


class CatalogFixture(DuckDBCatalogBase):
    def _prepare(self, connection: duckdb.DuckDBPyConnection) -> None:
        connection.execute("CREATE TABLE t(id INTEGER, name VARCHAR)")
        connection.execute("INSERT INTO t VALUES (1, 'a'), (2, 'b')")

    def attach_sql(self) -> str:
        return ""


def test_glue_hive_attach_and_dialect():
    connector = GlueHiveConnector(
        ConnectionConfig(type="glue_hive", options={"region": "us-east-1"}), {}
    )

    assert connector.dialect_name == "duckdb"
    assert "TYPE glue" in connector.attach_sql()
    assert "READ_ONLY true" in connector.attach_sql()


def test_glue_hive_attach_uses_account_and_catalog():
    connector = GlueHiveConnector(
        ConnectionConfig(
            type="glue_hive",
            options={"region": "us-east-1", "account_id": "123", "catalog": "sales"},
        ),
        {},
    )

    sql = connector.attach_sql()
    assert "'123:sales'" in sql
    assert "TYPE glue" in sql


def test_glue_iceberg_attach_and_dialect():
    connector = GlueIcebergConnector(
        ConnectionConfig(
            type="glue_iceberg",
            options={"region": "us-east-1", "account_id": "123"},
        ),
        {},
    )

    sql = connector.attach_sql()
    assert "TYPE iceberg" in sql
    assert "ENDPOINT_TYPE 'glue'" in sql
    assert "READ_ONLY true" in sql
    assert "123" in sql


@pytest.mark.live
@pytest.mark.skipif(not os.environ.get("DQDIFF_REAL_AWS"), reason="requires AWS credentials")
def test_live_glue_hive_attach():
    connector = GlueHiveConnector(
        ConnectionConfig(
            type="glue_hive",
            options={"region": os.environ.get("DQDIFF_GLUE_REGION", "ap-southeast-1")},
        ),
        {},
    )
    connector.connect()
    connector.close()


@pytest.mark.live
@pytest.mark.skipif(not os.environ.get("DQDIFF_REAL_AWS"), reason="requires AWS credentials")
def test_live_glue_iceberg_attach():
    connector = GlueIcebergConnector(
        ConnectionConfig(
            type="glue_iceberg",
            options={
                "region": os.environ.get("DQDIFF_GLUE_REGION", "ap-southeast-1"),
                "account_id": os.environ.get("DQDIFF_GLUE_ACCOUNT_ID", ""),
            },
        ),
        {},
    )
    connector.connect()
    connector.close()


def test_duckdb_catalog_reads_and_scans():
    connector = CatalogFixture(ConnectionConfig(type="test"), {})
    connector.connect()
    ref = SourceRef(connection="test", table="t")

    assert [column.name for column in connector.get_columns(ref)] == ["id", "name"]
    rows = connector.scan_by_keys(ref, ["id"], pa.table({"id": [2]}), ["name"]).read_all()

    assert rows.to_pylist() == [{"name": "b"}]
    connector.close()
