import pytest
from typer.testing import CliRunner

from dqdiff.cli import app
from dqdiff.config.models import ConnectionConfig
from dqdiff.connectors.catalog import CONNECTORS, connector_rows
from dqdiff.connectors.glue_hive.connector import GlueHiveConnector
from dqdiff.connectors.glue_iceberg.connector import GlueIcebergConnector
from dqdiff.connectors.maxcompute.connector import MaxComputeConnector
from dqdiff.connectors.mssql.connector import MSSQLConnector
from dqdiff.connectors.mysql.connector import MySQLConnector
from dqdiff.connectors.oracle.connector import OracleConnector
from dqdiff.connectors.paimon.connector import PaimonConnector
from dqdiff.connectors.postgres.connector import PostgresConnector
from dqdiff.dialects.registry import DialectRegistry

CONNECTOR_CLASSES = [
    GlueHiveConnector,
    GlueIcebergConnector,
    MaxComputeConnector,
    PaimonConnector,
    MSSQLConnector,
    OracleConnector,
    PostgresConnector,
    MySQLConnector,
]


@pytest.mark.parametrize("connector_class", CONNECTOR_CLASSES)
def test_connector_declares_a_registered_dialect(connector_class):
    connector = connector_class(ConnectionConfig(type="test"), {})

    dialects = DialectRegistry()
    dialects.load_entry_points()

    assert connector.dialect_name
    assert dialects.get(connector.dialect_name) is not None


def test_catalog_covers_every_connector():
    names = {spec.name for spec in CONNECTORS}

    assert names == {
        "glue_hive",
        "glue_iceberg",
        "maxcompute",
        "paimon",
        "mssql",
        "oracle",
        "postgres",
        "mysql",
    }


@pytest.mark.parametrize(
    ("connector_class", "name"),
    [
        (MySQLConnector, "mysql"),
        (MSSQLConnector, "mssql"),
        (PostgresConnector, "postgres"),
    ],
)
def test_remote_catalog_aliases_are_not_sql_prefixes(connector_class, name):
    connector = connector_class(ConnectionConfig(type=name, options={"alias": "remote_alias"}), {})

    assert connector.catalog_prefix is None


def test_extension_only_connectors_hint_duckdb_install():
    rows = connector_rows(set(), lambda name: False)
    status = {name: (state, hint) for name, _, state, hint in rows}

    assert status["postgres"] == ("not installed", "INSTALL postgres;")
    assert status["mysql"] == ("not installed", "INSTALL mysql;")
    assert status["mssql"] == ("not installed", "INSTALL mssql;")
    assert status["glue_hive"] == ("not installed", "INSTALL glue;")
    assert status["glue_iceberg"] == ("not installed", "INSTALL iceberg;")


def test_catalog_reports_missing_extras():
    rows = connector_rows({"postgres"}, lambda name: name == "oracledb")
    status = {name: (state, hint) for name, _, state, hint in rows}

    assert status["postgres"][0] == "ready"
    assert status["oracle"][0] == "ready"
    assert status["maxcompute"][0] == "not installed"
    assert "dqdiff[maxcompute]" in status["maxcompute"][1]
    assert status["paimon"][0] == "not installed"
    assert "dqdiff[paimon]" in status["paimon"][1]


def test_connectors_list_reports_install_state(monkeypatch):
    monkeypatch.setattr("dqdiff.cli._installed_extensions", lambda: {"postgres"})
    monkeypatch.setattr("dqdiff.cli._has_module", lambda name: name == "oracledb")

    result = CliRunner().invoke(app, ["connectors", "list"])

    assert result.exit_code == 0
    assert "postgres\tpostgres\tready" in result.stdout
    assert "oracle\toracle\tready" in result.stdout
    assert 'pip install "dqdiff[maxcompute]"' in result.stdout
