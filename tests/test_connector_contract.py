import pyarrow as pa
import pytest

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo, Partition
from dqdiff.connectors.fake import FakeConnector
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.connectors.shared import load_extension
from dqdiff.dialects.base import Dialect
from dqdiff.dialects.registry import DialectRegistry
from dqdiff.errors import ConnectorNotInstalledError


class StubDialect(Dialect):
    name = "fake"

    def quote(self, identifier: str) -> str:
        return identifier

    def canonical_cast(self, expr: str, column: ColumnInfo) -> str:
        return expr

    def hash(self, expr: str, algorithm: str) -> str:
        return expr

    def concat(self, parts, separator: str) -> str:
        return separator.join(parts)

    def row_hash(self, columns, key, algorithm: str) -> str:
        return "hash"

    def key_expr(self, columns) -> str:
        return "key"

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        return None


def source(table: str = "t") -> SourceRef:
    return SourceRef(connection="fake", table=table)


def connector() -> FakeConnector:
    return FakeConnector(
        tables={
            "t": pa.table({"id": [1, 2], "name": ["a", "b"]}),
            "people": pa.table({"id": [1], "name": ["Ada"]}),
        },
        partitions={"t": [Partition({"dt": "2026-12-01"})]},
    )


def test_schema_and_estimates():
    c = connector()

    columns = c.get_columns(source())
    assert [column.name for column in columns] == ["id", "name"]
    assert c.estimate_rows(source()) == 2


def test_execute_arrow():
    c = connector()

    table = c.execute_arrow("SELECT name FROM t WHERE id = 2").read_all()

    assert table.to_pylist() == [{"name": "b"}]


def test_scan_by_keys_filters_and_projects():
    c = connector()
    keys = pa.table({"id": [2]})

    table = c.scan_by_keys(source(), ["id"], keys, ["name"]).read_all()

    assert table.to_pylist() == [{"name": "b"}]


def test_list_partitions():
    c = connector()

    assert c.list_partitions(source()) == [Partition({"dt": "2026-12-01"})]


def test_missing_extension_error_names_the_fix():
    class Connection:
        def execute(self, sql):
            raise RuntimeError("not found")

    with pytest.raises(ConnectorNotInstalledError, match=r"INSTALL mssql"):
        load_extension(Connection(), "mssql", "mssql")


def test_registry_creates_registered_connector():
    registry = ConnectorRegistry()
    registry.register("fake", lambda connection, secrets: connector())

    created = registry.create(ConnectionConfig(type="fake"), {})

    assert isinstance(created, FakeConnector)


def test_registry_rejects_unknown_connector():
    registry = ConnectorRegistry()

    with pytest.raises(KeyError):
        registry.create(ConnectionConfig(type="missing"), {})


def test_dialect_registry_resolves_names():
    registry = DialectRegistry()
    registry.register("fake", StubDialect)

    assert registry.get("fake").name == "fake"
    with pytest.raises(KeyError):
        registry.get("missing")


def test_fake_dialect_name_resolves():
    dialect = DialectRegistry()
    dialect.register("fake", StubDialect)

    assert dialect.get(connector().dialect_name).name == "fake"
