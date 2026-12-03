import os
from collections.abc import Callable
from dataclasses import dataclass

import pytest

from dqdiff.config.models import ConnectionConfig
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.maxcompute.connector import MaxComputeConnector
from dqdiff.connectors.maxcompute.dialect import MaxComputeDialect
from dqdiff.connectors.mssql.connector import MSSQLConnector
from dqdiff.connectors.mssql.dialect import MSSQLDialect
from dqdiff.connectors.mysql.connector import MySQLConnector
from dqdiff.connectors.mysql.dialect import MySQLDialect
from dqdiff.connectors.oracle.connector import OracleConnector
from dqdiff.connectors.oracle.dialect import OracleDialect
from dqdiff.connectors.paimon.connector import PaimonConnector
from dqdiff.connectors.paimon.dialect import PaimonDialect
from dqdiff.connectors.postgres.connector import PostgresConnector
from dqdiff.connectors.postgres.dialect import PostgresDialect
from tests.hash_reference import row_hash

COLUMNS = [{"name": "v", "type": "VARCHAR"}]
FEATURE = {"v": "fixture"}
EXPECTED = row_hash(COLUMNS, FEATURE)


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def maxcompute():
    return MaxComputeConnector(
        ConnectionConfig(
            type="maxcompute",
            options={
                "project": env("DQDIFF_MAXCOMPUTE_PROJECT"),
                "endpoint": env("DQDIFF_MAXCOMPUTE_ENDPOINT"),
            },
        ),
        {
            "access_key_id": env("DQDIFF_MAXCOMPUTE_KEY_ID"),
            "access_key_secret": env("DQDIFF_MAXCOMPUTE_KEY_SECRET"),
        },
    ), "SELECT {expr} AS h FROM (SELECT 'fixture' AS v) t"


def paimon():
    return PaimonConnector(
        ConnectionConfig(
            type="paimon",
            options={
                "region": env("DQDIFF_PAIMON_REGION"),
                "catalog": env("DQDIFF_PAIMON_CATALOG"),
                "endpoint": env("DQDIFF_PAIMON_ENDPOINT"),
            },
        ),
        {
            "access_key_id": env("DQDIFF_PAIMON_KEY_ID"),
            "access_key_secret": env("DQDIFF_PAIMON_KEY_SECRET"),
        },
    ), "SELECT {expr} AS h FROM (SELECT 'fixture' AS v) t"


def mssql():
    return MSSQLConnector(
        ConnectionConfig(
            type="mssql",
            options={
                "server": env("DQDIFF_MSSQL_SERVER"),
                "database": env("DQDIFF_MSSQL_DATABASE"),
            },
        ),
        {"user": env("DQDIFF_MSSQL_USER"), "password": env("DQDIFF_MSSQL_PASSWORD")},
    ), "SELECT {expr} AS h"


def oracle():
    return OracleConnector(
        ConnectionConfig(
            type="oracle",
            options={"dsn": env("DQDIFF_ORACLE_DSN"), "schema": env("DQDIFF_ORACLE_SCHEMA")},
        ),
        {"user": env("DQDIFF_ORACLE_USER"), "password": env("DQDIFF_ORACLE_PASSWORD")},
    ), "SELECT {expr} AS h FROM dual"


def postgres():
    return PostgresConnector(
        ConnectionConfig(
            type="postgres",
            options={
                "host": env("DQDIFF_POSTGRES_HOST"),
                "database": env("DQDIFF_POSTGRES_DATABASE"),
            },
        ),
        {
            "user": env("DQDIFF_POSTGRES_USER"),
            "password": env("DQDIFF_POSTGRES_PASSWORD"),
        },
    ), "SELECT {expr} AS h"


def mysql():
    return MySQLConnector(
        ConnectionConfig(
            type="mysql",
            options={
                "host": env("DQDIFF_MYSQL_HOST"),
                "database": env("DQDIFF_MYSQL_DATABASE"),
            },
        ),
        {"user": env("DQDIFF_MYSQL_USER"), "password": env("DQDIFF_MYSQL_PASSWORD")},
    ), "SELECT {expr} AS h"


@dataclass(frozen=True)
class LiveEngine:
    name: str
    build: Callable
    dialect: object
    env: tuple[str, ...]


ENGINES = [
    LiveEngine(
        "maxcompute",
        maxcompute,
        MaxComputeDialect(),
        ("DQDIFF_MAXCOMPUTE_PROJECT", "DQDIFF_MAXCOMPUTE_ENDPOINT"),
    ),
    LiveEngine(
        "paimon",
        paimon,
        PaimonDialect(),
        ("DQDIFF_PAIMON_CATALOG", "DQDIFF_PAIMON_ENDPOINT"),
    ),
    LiveEngine(
        "mssql",
        mssql,
        MSSQLDialect(),
        ("DQDIFF_MSSQL_SERVER", "DQDIFF_MSSQL_DATABASE"),
    ),
    LiveEngine("oracle", oracle, OracleDialect(), ("DQDIFF_ORACLE_DSN",)),
    LiveEngine(
        "postgres",
        postgres,
        PostgresDialect(),
        ("DQDIFF_POSTGRES_HOST", "DQDIFF_POSTGRES_DATABASE"),
    ),
    LiveEngine(
        "mysql",
        mysql,
        MySQLDialect(),
        ("DQDIFF_MYSQL_HOST", "DQDIFF_MYSQL_DATABASE"),
    ),
]


@pytest.mark.live
@pytest.mark.parametrize("engine", ENGINES, ids=[engine.name for engine in ENGINES])
def test_live_engine_reference_hash(engine):
    missing = [name for name in engine.env if not os.environ.get(name)]
    if missing:
        pytest.skip(f"missing environment: {', '.join(missing)}")

    connector, query = engine.build()
    expression = engine.dialect.row_hash(
        [ColumnInfo(column["name"], column["type"]) for column in COLUMNS],
        None,
        "md5",
    )
    connector.connect()
    try:
        table = connector.execute_arrow(query.format(expr=expression)).read_all()
    finally:
        connector.close()

    assert table.num_rows == 1
    assert str(table.column(0)[0].as_py()).lower() == EXPECTED
