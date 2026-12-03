import contextlib
import os
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass

import pytest

REAL_DB = os.environ.get("DQDIFF_REAL_DB") == "1"


def _podman(*args: str, input_text: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["podman", *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        input=input_text,
    )


def _container_exists(name: str) -> bool:
    return (
        subprocess.run(
            ["podman", "container", "exists", name],
            capture_output=True,
            text=True,
        ).returncode
        == 0
    )


@dataclass
class Database:
    name: str
    container: str
    sql: Callable[[str], None]
    connection: dict
    created: bool = False


def _wait(description: str, probe: Callable[[], bool], timeout: float = 180.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if probe():
                return
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError(f"timed out waiting for {description}")


def _start(name: str, image: str, args: list[str], probe: Callable[[], bool]) -> bool:
    created = False
    if not _container_exists(name):
        _podman("run", "-d", "--name", name, *args, image)
        created = True
    _wait(name, probe)
    return created


@pytest.fixture(scope="module")
def postgres() -> Database:
    if not REAL_DB:
        pytest.skip("set DQDIFF_REAL_DB=1 to run real database tests")
    name = "dqdiff-it-postgres"
    created = _start(
        name,
        "docker.io/library/postgres:17-alpine",
        [
            "-e",
            "POSTGRES_PASSWORD=secret",
            "-e",
            "POSTGRES_DB=dqdiff",
            "-p",
            "55432:5432",
        ],
        lambda: (
            _podman("exec", name, "pg_isready", "-U", "postgres", "-d", "dqdiff").returncode == 0
        ),
    )

    def sql(statement: str) -> None:
        _podman(
            "exec",
            "-i",
            name,
            "psql",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "postgres",
            "-d",
            "dqdiff",
            input_text=statement,
        )

    database = Database(
        name="postgres",
        container=name,
        sql=sql,
        connection={
            "host": "localhost",
            "port": 55432,
            "database": "dqdiff",
            "user": "postgres",
            "password": "secret",
            "sslmode": "disable",
        },
        created=created,
    )
    try:
        yield database
    finally:
        try:
            sql("DROP TABLE IF EXISTS dqdiff_it; DROP TABLE IF EXISTS dqdiff_dupes;")
        finally:
            if created:
                subprocess.run(["podman", "rm", "-f", name], capture_output=True)


@pytest.fixture(scope="module")
def mssql() -> Database:
    if not REAL_DB:
        pytest.skip("set DQDIFF_REAL_DB=1 to run real database tests")
    name = "dqdiff-it-mssql"
    password = "Dqdiff!Passw0rd"
    created = _start(
        name,
        "mcr.microsoft.com/mssql/server:2022-latest",
        [
            "-e",
            "ACCEPT_EULA=Y",
            "-e",
            f"MSSQL_SA_PASSWORD={password}",
            "-e",
            "MSSQL_PID=Developer",
            "-p",
            "51433:1433",
        ],
        lambda: _mssql_sqlcmd(name, password, "master", "SELECT 1").returncode == 0,
    )

    def sql(statement: str) -> None:
        result = _mssql_sqlcmd(name, password, "dqdiff", statement)
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)

    _mssql_sqlcmd(
        name,
        password,
        "master",
        "IF DB_ID('dqdiff') IS NULL CREATE DATABASE dqdiff",
    )
    database = Database(
        name="mssql",
        container=name,
        sql=sql,
        connection={
            "server": "localhost,51433",
            "database": "dqdiff",
            "user": "sa",
            "password": password,
            "encrypt": True,
            "trust_server_certificate": True,
        },
        created=created,
    )
    try:
        yield database
    finally:
        try:
            sql("DROP TABLE IF EXISTS dqdiff_it; DROP TABLE IF EXISTS dqdiff_dupes;")
        finally:
            if created:
                subprocess.run(["podman", "rm", "-f", name], capture_output=True)


def _mssql_sqlcmd(container: str, password: str, database: str, statement: str):
    for path in ("/opt/mssql-tools18/bin/sqlcmd", "/opt/mssql-tools/bin/sqlcmd"):
        script = (
            f"if [ -x {path} ]; then "
            f"exec {path} -S localhost -U sa -P '{password}' -C -b -d {database} -i /dev/stdin; "
            "fi"
        )
        result = subprocess.run(
            ["podman", "exec", "-i", container, "bash", "-lc", script],
            input=statement,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 127 or "not found" not in result.stderr:
            return result
    return result


@pytest.fixture(scope="module")
def oracle() -> Database:
    if not REAL_DB:
        pytest.skip("set DQDIFF_REAL_DB=1 to run real database tests")
    name = "dqdiff-it-oracle"
    created = _start(
        name,
        "docker.io/gvenzl/oracle-free:23-slim",
        [
            "-e",
            "ORACLE_PASSWORD=secret",
            "-e",
            "APP_USER=dqdiff",
            "-e",
            "APP_USER_PASSWORD=secret",
            "-p",
            "51521:1521",
        ],
        lambda: _oracle_sql(name, "SELECT 1 FROM dual").returncode == 0,
    )

    def sql(statement: str) -> None:
        result = _oracle_sql(name, statement)
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)

    database = Database(
        name="oracle",
        container=name,
        sql=sql,
        connection={
            "dsn": "localhost:51521/freepdb1",
            "user": "dqdiff",
            "password": "secret",
            "schema": "DQDIFF",
            "require_tls": False,
        },
        created=created,
    )
    for table in ("dqdiff_it", "dqdiff_dupes"):
        with contextlib.suppress(Exception):
            sql(f"DROP TABLE {table}")
    try:
        yield database
    finally:
        for table in ("dqdiff_it", "dqdiff_dupes"):
            with contextlib.suppress(Exception):
                sql(f"DROP TABLE {table}")
        if created:
            subprocess.run(["podman", "rm", "-f", name], capture_output=True)


def _oracle_sql(container: str, statement: str):
    body = statement.strip()
    if not body.endswith(";"):
        body += ";"
    script = "WHENEVER SQLERROR EXIT SQL.SQLCODE\n" + body + "\nEXIT;\n"
    return subprocess.run(
        [
            "podman",
            "exec",
            "-i",
            container,
            "sqlplus",
            "-s",
            "dqdiff/secret@//localhost/freepdb1",
        ],
        input=script,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


@pytest.fixture(scope="module")
def mysql() -> Database:
    if not REAL_DB:
        pytest.skip("set DQDIFF_REAL_DB=1 to run real database tests")
    name = "dqdiff-it-mysql"
    created = _start(
        name,
        "docker.io/library/mysql:8.4",
        [
            "-e",
            "MYSQL_ROOT_PASSWORD=secret",
            "-e",
            "MYSQL_DATABASE=dqdiff",
            "-p",
            "53306:3306",
        ],
        lambda: (
            _podman("exec", name, "mysql", "-uroot", "-psecret", "-e", "SELECT 1").returncode == 0
        ),
    )

    def sql(statement: str) -> None:
        _podman(
            "exec",
            "-i",
            name,
            "mysql",
            "--default-character-set=utf8mb4",
            "-uroot",
            "-psecret",
            "dqdiff",
            input_text=statement,
        )

    database = Database(
        name="mysql",
        container=name,
        sql=sql,
        connection={
            "host": "localhost",
            "port": 53306,
            "database": "dqdiff",
            "user": "root",
            "password": "secret",
            "ssl_mode": "disabled",
        },
        created=created,
    )
    try:
        yield database
    finally:
        try:
            sql("DROP TABLE IF EXISTS dqdiff_it; DROP TABLE IF EXISTS dqdiff_dupes;")
        finally:
            if created:
                subprocess.run(["podman", "rm", "-f", name], capture_output=True)
