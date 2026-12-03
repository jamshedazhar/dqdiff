import pyarrow as pa
import pytest

from dqdiff.config.models import ConnectionConfig
from dqdiff.connectors.fake import FakeConnector
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.dialects.registry import DialectRegistry
from dqdiff.errors import ConnectorNotInstalledError


class MissingConnector(FakeConnector):
    dialect_name = "missing"

    def connect(self) -> None:
        raise ImportError("No module named 'odps'")


class CustomConnector(FakeConnector):
    dialect_name = "custom"


def test_open_converts_missing_optional_dependency():
    registry = ConnectorRegistry()
    registry.register("maxcompute", lambda connection, secrets: MissingConnector({}))

    with pytest.raises(ConnectorNotInstalledError, match=r"dqdiff\[maxcompute\]"):
        registry.open(ConnectionConfig(type="maxcompute"), {})


def test_custom_connector_and_dialect_register_without_core_changes():
    connectors = ConnectorRegistry()
    connectors.register(
        "custom", lambda connection, secrets: CustomConnector({"t": pa.table({"id": [1]})})
    )
    dialects = DialectRegistry()
    dialects.register("custom", DuckDBDialect)

    connector = connectors.create(ConnectionConfig(type="custom"), {})

    assert connectors.open(ConnectionConfig(type="custom"), {}).dialect_name == "custom"
    assert dialects.get(connector.dialect_name).name == "duckdb"


def test_dlf_paimon_alias_resolves_to_paimon():
    registry = ConnectorRegistry()
    registry.register("paimon", lambda connection, secrets: CustomConnector({}))

    connector = registry.create(ConnectionConfig(type="dlf_paimon"), {})

    assert isinstance(connector, CustomConnector)


def test_load_entry_points_survives_uninstalled_connectors():
    registry = ConnectorRegistry()

    registry.load_entry_points()
