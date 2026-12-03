import contextlib
import datetime as dt
import uuid
from decimal import Decimal

import pyarrow as pa
import pytest

from dqdiff.config.models import (
    ConnectionConfig,
    MappingConfig,
    RuntimeConfig,
    SourceRef,
    TableMapping,
)
from dqdiff.connectors.fake import FakeConnector
from dqdiff.connectors.mssql.connector import MSSQLConnector
from dqdiff.connectors.mysql.connector import MySQLConnector
from dqdiff.connectors.oracle.connector import OracleConnector
from dqdiff.connectors.postgres.connector import PostgresConnector
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.dialects.registry import DialectRegistry
from dqdiff.engine.compare import DuckDiffEngine
from dqdiff.engine.orchestrator import Orchestrator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.state.store import StateStore

pytestmark = pytest.mark.real_db

ROWS = {
    "id": pa.array([1, 2, 3], pa.int64()),
    "name": pa.array(["alpha", None, "héllo-世界"], pa.string()),
    "amount": pa.array(
        [Decimal("1.2000"), Decimal("-0.5000"), Decimal("123456789.1234")],
        pa.decimal128(18, 4),
    ),
    "score": pa.array([0.1, -0.5, 1e20], pa.float64()),
    "created": pa.array(
        [
            dt.datetime(2026, 12, 3, 1, 2, 3, 123456),
            dt.datetime(2026, 12, 3, 2, 3, 4),
            None,
        ],
        pa.timestamp("us"),
    ),
    "payload": pa.array([b"\x00\xff", b"\x01\x02", None], pa.binary()),
}


def table(rows: dict | None = None) -> pa.Table:
    return pa.table(rows or ROWS)


def ascii_table() -> dict:
    rows = dict(ROWS)
    rows["name"] = pa.array(["alpha", None, "hello"], pa.string())
    return rows


def changed(rows: dict | None = None) -> pa.Table:
    values = dict(rows or ROWS)
    values["amount"] = pa.array(
        [Decimal("1.2000"), Decimal("-0.5001"), Decimal("123456789.1234")],
        pa.decimal128(18, 4),
    )
    return pa.table(values)


def connector_factories() -> dict[str, object]:
    return {
        "postgres": lambda connection, secrets: PostgresConnector(connection, secrets),
        "mysql": lambda connection, secrets: MySQLConnector(connection, secrets),
        "mssql": lambda connection, secrets: MSSQLConnector(connection, secrets),
        "oracle": lambda connection, secrets: OracleConnector(connection, secrets),
    }


def run_report(
    database,
    tmp_path,
    mode="tiered",
    key=("id",),
    dupes=False,
    destination=None,
    rows=None,
):
    registry = ConnectorRegistry()
    for name, factory in connector_factories().items():
        registry.register(name, factory)
    registry.register(
        "fake",
        lambda connection, secrets: FakeConnector(
            {
                "same": (
                    table(rows)
                    if not dupes
                    else pa.table({"id": [1, 1, 2], "name": ["a", "b", "c"]})
                ),
                "bad": changed(rows) if not dupes else table(rows),
            }
        ),
    )
    dialects = DialectRegistry()
    dialects.load_entry_points()
    dialects.register("fake", DuckDBDialect)
    source_table = "dqdiff_dupes" if dupes else "dqdiff_it"
    destination = destination or ("same" if dupes else "bad")
    config = MappingConfig(
        connections={
            "src": ConnectionConfig(type=database.name, options=database.connection),
            "dst": ConnectionConfig(type="fake", options={}),
        },
        runtime=RuntimeConfig(temp_dir=tmp_path / "temp", max_rows_per_chunk=100),
        tables=[
            TableMapping(
                name="real",
                source=SourceRef(connection="src", table=source_table),
                destination=SourceRef(connection="dst", table=destination),
                key=list(key) if key else None,
                mode=mode,
            )
        ],
    )
    state = StateStore(tmp_path / f"state-{uuid.uuid4().hex}.duckdb")
    session = DuckDBSession(config.runtime)
    try:
        orchestrator = Orchestrator(
            config,
            state,
            registry,
            dialects,
            session,
            DuckDiffEngine(session),
            secrets={
                "src": {
                    "user": database.connection.get("user"),
                    "password": database.connection.get("password"),
                }
            },
        )
        return orchestrator.run(uuid.uuid4().hex)
    finally:
        session.close()
        state.close()


def assert_clean(report):
    assert report.status == "clean", report.tables[0].error
    assert report.tables[0].identical == 3
    assert report.tables[0].rows_scanned == 6


def test_postgres_clean_and_mismatch(postgres, tmp_path):
    postgres.sql(
        """
        DROP TABLE IF EXISTS dqdiff_it;
        CREATE TABLE dqdiff_it(
            id BIGINT PRIMARY KEY,
            name TEXT,
            amount NUMERIC(18,4),
            score DOUBLE PRECISION,
            created TIMESTAMP,
            payload BYTEA
        );
        INSERT INTO dqdiff_it VALUES
            (1, 'alpha', 1.2000, 0.1, TIMESTAMP '2026-12-03 01:02:03.123456', '\\x00ff'),
            (2, NULL, -0.5000, -0.5, TIMESTAMP '2026-12-03 02:03:04', '\\x0102'),
            (3, 'héllo-世界', 123456789.1234, 1e20, NULL, NULL);
        """
    )
    report = run_report(postgres, tmp_path)

    assert report.status == "mismatch", report.tables[0].error
    assert report.tables[0].different == 1
    assert report.tables[0].left_only == 0
    assert report.tables[0].right_only == 0


def test_postgres_clean_against_matching_duckdb_table(postgres, tmp_path):
    postgres.sql(
        """
        DROP TABLE IF EXISTS dqdiff_it;
        CREATE TABLE dqdiff_it(
            id BIGINT PRIMARY KEY,
            name TEXT,
            amount NUMERIC(18,4),
            score DOUBLE PRECISION,
            created TIMESTAMP,
            payload BYTEA
        );
        INSERT INTO dqdiff_it VALUES
            (1, 'alpha', 1.2000, 0.1, TIMESTAMP '2026-12-03 01:02:03.123456', '\\x00ff'),
            (2, NULL, -0.5000, -0.5, TIMESTAMP '2026-12-03 02:03:04', '\\x0102'),
            (3, 'héllo-世界', 123456789.1234, 1e20, NULL, NULL);
        """
    )
    report = run_report(postgres, tmp_path, destination="same")
    assert_clean(report)


def test_postgres_duplicate_keys(postgres, tmp_path):
    postgres.sql(
        """
        DROP TABLE IF EXISTS dqdiff_dupes;
        CREATE TABLE dqdiff_dupes(id BIGINT, name TEXT);
        INSERT INTO dqdiff_dupes VALUES (1, 'a'), (1, 'b'), (2, 'c');
        """
    )
    report = run_report(postgres, tmp_path, dupes=True)

    assert report.status == "mismatch"
    assert report.tables[0].duplicate_keys > 0


def test_mysql_clean_and_mismatch(mysql, tmp_path):
    mysql.sql(
        """
        DROP TABLE IF EXISTS dqdiff_it;
        CREATE TABLE dqdiff_it(
            id BIGINT PRIMARY KEY,
            name VARCHAR(100),
            amount DECIMAL(18,4),
            score DOUBLE,
            created DATETIME(6),
            payload VARBINARY(16)
        );
        INSERT INTO dqdiff_it VALUES
            (1, 'alpha', 1.2000, 0.1, '2026-12-03 01:02:03.123456', x'00ff'),
            (2, NULL, -0.5000, -0.5, '2026-12-03 02:03:04', x'0102'),
            (3, CONVERT(0x68C3A96C6C6F2DE4B896E7958C USING utf8mb4), 123456789.1234,
             1e20, NULL, NULL);
        """
    )
    report = run_report(mysql, tmp_path)

    assert report.status == "mismatch", report.tables[0].error
    assert report.tables[0].different == 1


def test_mysql_clean_against_matching_duckdb_table(mysql, tmp_path):
    mysql.sql(
        """
        DROP TABLE IF EXISTS dqdiff_it;
        CREATE TABLE dqdiff_it(
            id BIGINT PRIMARY KEY,
            name VARCHAR(100),
            amount DECIMAL(18,4),
            score DOUBLE,
            created DATETIME(6),
            payload VARBINARY(16)
        );
        INSERT INTO dqdiff_it VALUES
            (1, 'alpha', 1.2000, 0.1, '2026-12-03 01:02:03.123456', x'00ff'),
            (2, NULL, -0.5000, -0.5, '2026-12-03 02:03:04', x'0102'),
            (3, CONVERT(0x68C3A96C6C6F2DE4B896E7958C USING utf8mb4), 123456789.1234,
             1e20, NULL, NULL);
        """
    )
    report = run_report(mysql, tmp_path, destination="same")

    assert_clean(report)


def test_mysql_duplicate_keys(mysql, tmp_path):
    mysql.sql(
        """
        DROP TABLE IF EXISTS dqdiff_dupes;
        CREATE TABLE dqdiff_dupes(id BIGINT, name VARCHAR(100));
        INSERT INTO dqdiff_dupes VALUES (1, 'a'), (1, 'b'), (2, 'c');
        """
    )
    report = run_report(mysql, tmp_path, dupes=True)

    assert report.status == "mismatch"
    assert report.tables[0].duplicate_keys > 0


def test_mssql_clean_and_mismatch(mssql, tmp_path):
    mssql.sql(
        """
        DROP TABLE IF EXISTS dqdiff_it;
        CREATE TABLE dqdiff_it(
            id BIGINT PRIMARY KEY,
            name NVARCHAR(100),
            amount DECIMAL(18,4),
            score FLOAT,
            created DATETIME2(6),
            payload VARBINARY(16)
        );
        INSERT INTO dqdiff_it VALUES
            (1, 'alpha', 1.2000, 0.1, '2026-12-03T01:02:03.123456', 0x00FF),
            (2, NULL, -0.5000, -0.5, '2026-12-03T02:03:04', 0x0102),
            (3, 'hello', 123456789.1234, 1e20, NULL, NULL);
        """
    )
    report = run_report(mssql, tmp_path, rows=ascii_table())

    assert report.status == "mismatch", report.tables[0].error
    assert report.tables[0].different == 1


def test_mssql_clean_against_matching_duckdb_table(mssql, tmp_path):
    mssql.sql(
        """
        DROP TABLE IF EXISTS dqdiff_it;
        CREATE TABLE dqdiff_it(
            id BIGINT PRIMARY KEY,
            name NVARCHAR(100),
            amount DECIMAL(18,4),
            score FLOAT,
            created DATETIME2(6),
            payload VARBINARY(16)
        );
        INSERT INTO dqdiff_it VALUES
            (1, 'alpha', 1.2000, 0.1, '2026-12-03T01:02:03.123456', 0x00FF),
            (2, NULL, -0.5000, -0.5, '2026-12-03T02:03:04', 0x0102),
            (3, 'hello', 123456789.1234, 1e20, NULL, NULL);
        """
    )
    report = run_report(mssql, tmp_path, destination="same", rows=ascii_table())

    assert_clean(report)


def test_mssql_duplicate_keys(mssql, tmp_path):
    mssql.sql(
        """
        DROP TABLE IF EXISTS dqdiff_dupes;
        CREATE TABLE dqdiff_dupes(id BIGINT, name NVARCHAR(100));
        INSERT INTO dqdiff_dupes VALUES (1, 'a'), (1, 'b'), (2, 'c');
        """
    )
    report = run_report(mssql, tmp_path, dupes=True, rows=ascii_table())

    assert report.status == "mismatch"
    assert report.tables[0].duplicate_keys > 0


def test_oracle_clean_and_mismatch(oracle, tmp_path):
    with contextlib.suppress(Exception):
        oracle.sql("DROP TABLE dqdiff_it")
    oracle.sql(
        """
        CREATE TABLE dqdiff_it(
            id NUMBER(18) PRIMARY KEY,
            name VARCHAR2(100),
            amount NUMBER(18,4),
            score BINARY_DOUBLE,
            created TIMESTAMP(6),
            payload RAW(16)
        );
        INSERT INTO dqdiff_it VALUES
            (1, 'alpha', 1.2000, 0.1, TIMESTAMP '2026-12-03 01:02:03.123456', HEXTORAW('00FF'));
        INSERT INTO dqdiff_it VALUES
            (2, NULL, -0.5000, -0.5, TIMESTAMP '2026-12-03 02:03:04', HEXTORAW('0102'));
        INSERT INTO dqdiff_it VALUES
            (3, 'hello', 123456789.1234, 1e20, NULL, NULL);
        """
    )
    report = run_report(oracle, tmp_path, rows=ascii_table())

    assert report.status == "mismatch", report.tables[0].error
    assert report.tables[0].different == 1


def test_oracle_clean_against_matching_duckdb_table(oracle, tmp_path):
    with contextlib.suppress(Exception):
        oracle.sql("DROP TABLE dqdiff_it")
    oracle.sql(
        """
        CREATE TABLE dqdiff_it(
            id NUMBER(18) PRIMARY KEY,
            name VARCHAR2(100),
            amount NUMBER(18,4),
            score BINARY_DOUBLE,
            created TIMESTAMP(6),
            payload RAW(16)
        );
        INSERT INTO dqdiff_it VALUES
            (1, 'alpha', 1.2000, 0.1, TIMESTAMP '2026-12-03 01:02:03.123456', HEXTORAW('00FF'));
        INSERT INTO dqdiff_it VALUES
            (2, NULL, -0.5000, -0.5, TIMESTAMP '2026-12-03 02:03:04', HEXTORAW('0102'));
        INSERT INTO dqdiff_it VALUES
            (3, 'hello', 123456789.1234, 1e20, NULL, NULL);
        """
    )
    report = run_report(oracle, tmp_path, destination="same", rows=ascii_table())

    assert_clean(report)


def test_oracle_duplicate_keys(oracle, tmp_path):
    oracle.sql(
        """
        CREATE TABLE dqdiff_dupes(id NUMBER(18), name VARCHAR2(100));
        INSERT INTO dqdiff_dupes VALUES (1, 'a');
        INSERT INTO dqdiff_dupes VALUES (1, 'b');
        INSERT INTO dqdiff_dupes VALUES (2, 'c');
        """
    )
    report = run_report(oracle, tmp_path, dupes=True, rows=ascii_table())

    assert report.status == "mismatch"
    assert report.tables[0].duplicate_keys > 0
