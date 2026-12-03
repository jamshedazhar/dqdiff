import duckdb
import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase


class QueryFixture(DuckDBCatalogBase):
    def _prepare(self, connection: duckdb.DuckDBPyConnection) -> None:
        connection.execute("CREATE TABLE t(id INTEGER, name VARCHAR)")
        connection.execute("INSERT INTO t VALUES (1, 'a'), (2, 'b')")

    def attach_sql(self) -> str:
        return ""


def test_duckdb_catalog_supports_query_schema_and_key_scan():
    connector = QueryFixture(ConnectionConfig(type="fake"), {})
    connector.connect()
    query = SourceRef(connection="fake", query="SELECT id, name FROM t")

    assert [column.name for column in connector.get_columns(query)] == ["id", "name"]
    rows = connector.scan_by_keys(query, ["id"], pa.table({"id": [2]}), ["name"]).read_all()
    assert rows.to_pylist() == [{"name": "b"}]
    connector.close()
