import datetime as dt
import os
import secrets
import shutil
import string
import subprocess
import tempfile
import time
from decimal import Decimal
from pathlib import Path

import pyarrow as pa

from dqdiff.security.redact import redact_text
from e2e_lib.benchmark import CleanupStat, SeedStat
from e2e_lib.config import ConfigError, MssqlConfig
from e2e_lib.datasets import TableSource
from e2e_lib.schema import column_specs, mssql_create_table_sql, mssql_staging_create_table_sql

CONTAINER_NAME = "dqdiff-e2e-mssql"
NULL_SENTINEL = "__DQDIFF_NULL__"
INSERT_BATCH = 1000


def _generate_password() -> str:
    alphabet = string.ascii_letters + string.digits + "!@#%^*-_=+"
    return "Dq1!" + "".join(secrets.choice(alphabet) for _ in range(24))


def container_run_args(config: MssqlConfig, password: str, name: str = CONTAINER_NAME) -> list[str]:
    return [
        "run",
        "-d",
        "--name",
        name,
        "-e",
        "ACCEPT_EULA=Y",
        "-e",
        f"MSSQL_SA_PASSWORD={password}",
        "-e",
        "MSSQL_PID=Developer",
        "-p",
        f"{config.port}:1433",
        config.image,
    ]


def mssql_connection_options(config: MssqlConfig) -> dict[str, object]:
    return {
        "server": f"localhost,{config.port}",
        "database": config.database,
        "user": config.user,
        "encrypt": True,
        "trust_server_certificate": True,
    }


def _sql_literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float, Decimal)):
        return str(value)
    if isinstance(value, dt.datetime):
        return "'" + value.strftime("%Y-%m-%d %H:%M:%S.%f") + "'"
    if isinstance(value, dt.date):
        return "'" + value.isoformat() + "'"
    if isinstance(value, (bytes, bytearray)):
        return "0x" + bytes(value).hex()
    return "N'" + str(value).replace("'", "''") + "'"


def _tsv_value(value: object) -> str:
    if value is None:
        return NULL_SENTINEL
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, dt.datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S.%f")
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, (Decimal, float, int)):
        return str(value)
    return str(value).replace("\t", " ").replace("\n", " ").replace("\r", " ")


def _insert_batches(table: str, schema: pa.Schema, rows: list[list[object]]) -> list[str]:
    names = ", ".join(f"[{field.name}]" for field in schema)
    statements = []
    for offset in range(0, len(rows), INSERT_BATCH):
        chunk = rows[offset : offset + INSERT_BATCH]
        values = ", ".join("(" + ", ".join(_sql_literal(value) for value in row) + ")" for row in chunk)
        statements.append(f"INSERT INTO [{table}] ({names}) VALUES {values};")
    return statements


def _bulk_insert_sql(table: str, staging: str, remote: str, schema: pa.Schema) -> str:
    return (
        f"BULK INSERT [{staging}] FROM '{remote}' WITH "
        "(FIELDTERMINATOR='\\t', ROWTERMINATOR='0x0a', FIRSTROW=1, TABLOCK); "
        f"{_staging_insert_sql(table, staging, schema)} DROP TABLE [{staging}];"
    )


def _staging_insert_sql(table: str, staging: str, schema: pa.Schema) -> str:
    specs = column_specs(schema)
    columns = ", ".join(f"CAST(NULLIF([{spec.name}], N'{NULL_SENTINEL}') AS {spec.mssql_type})" for spec in specs)
    names = ", ".join(f"[{spec.name}]" for spec in specs)
    return f"INSERT INTO [{table}] ({names}) SELECT {columns} FROM [{staging}];"


class MssqlSeeder:
    def __init__(
        self,
        config: MssqlConfig,
        run_id: str,
        password: str | None = None,
        runtime: str | None = None,
    ) -> None:
        self.config = config
        self.run_id = run_id
        self._password = password or os.environ.get(config.password_env) or _generate_password()
        requested = runtime or config.runtime
        self.runtime = shutil.which(requested) or shutil.which("podman") or shutil.which("docker")
        if self.runtime is None:
            raise ConfigError("podman or docker is required for the MSSQL validation container")
        self.container = f"{CONTAINER_NAME}-{run_id}"

    @property
    def password(self) -> str:
        return self._password

    def _error_text(self, error: object) -> str:
        secrets = {"password": self.password, "env": {self.config.password_env: self.password}}
        return redact_text(str(error), secrets)

    def _sqlcmd(self, sql: str, database: str | None = None) -> subprocess.CompletedProcess:
        password = self.password.replace("'", "'\"'\"'")
        database = database or self.config.database
        script = (
            "if [ -x /opt/mssql-tools18/bin/sqlcmd ]; then "
            f"exec /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P '{password}' -C -b -h -1 -W "
            f"-d '{database}' -i /dev/stdin; "
            "fi; "
            "if [ -x /opt/mssql-tools/bin/sqlcmd ]; then "
            f"exec /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P '{password}' -C -b -h -1 -W "
            f"-d '{database}' -i /dev/stdin; "
            "fi; "
            "exit 127"
        )
        return subprocess.run(
            [self.runtime, "exec", "-i", self.container, "bash", "-lc", script],
            input=sql,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

    def start(self) -> None:
        subprocess.run([self.runtime, "rm", "-f", self.container], capture_output=True, text=True)
        result = subprocess.run(
            [self.runtime, *container_run_args(self.config, self.password, self.container)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            probe = self._sqlcmd("SELECT 1", database="master")
            if probe.returncode == 0:
                return
            time.sleep(2)
        raise RuntimeError("MSSQL container did not become ready")

    def prepare(self) -> None:
        result = self._sqlcmd(
            f"IF DB_ID(N'{self.config.database}') IS NULL CREATE DATABASE [{self.config.database}];",
            database="master",
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)

    def _count(self, table: str) -> int:
        result = self._sqlcmd(f"SET NOCOUNT ON; SELECT COUNT(*) FROM [{table}];")
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)
        lines = [line.strip() for line in result.stdout.splitlines() if line.strip().isdigit()]
        if not lines:
            raise RuntimeError(f"cannot parse row count: {result.stdout!r}")
        return int(lines[-1])

    def _seed_bulk(self, table: str, source: TableSource) -> int:
        staging = f"{table}_staging"
        create = self._sqlcmd(
            f"DROP TABLE IF EXISTS [{staging}]; {mssql_staging_create_table_sql(staging, source.schema)} "
            f"{mssql_create_table_sql(table, source.schema)}"
        )
        if create.returncode != 0:
            raise RuntimeError(create.stderr or create.stdout)
        with tempfile.TemporaryDirectory(prefix="dqdiff-mssql-") as directory:
            path = Path(directory) / f"{table}.tsv"
            with path.open("w", encoding="utf-8", newline="\n") as handle:
                for batch in source.batches():
                    for row in batch.to_pylist():
                        handle.write("\t".join(_tsv_value(row[field.name]) for field in batch.schema) + "\n")
            remote = f"/tmp/{table}.tsv"
            copied = subprocess.run(
                [self.runtime, "cp", str(path), f"{self.container}:{remote}"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if copied.returncode != 0:
                raise RuntimeError(copied.stderr or copied.stdout)
            result = self._sqlcmd(_bulk_insert_sql(table, staging, remote, source.schema))
            if result.returncode != 0:
                raise RuntimeError(result.stderr or result.stdout)
            return path.stat().st_size

    def _seed_insert(self, table: str, source: TableSource) -> int:
        create = self._sqlcmd(f"DROP TABLE IF EXISTS [{table}]; {mssql_create_table_sql(table, source.schema)}")
        if create.returncode != 0:
            raise RuntimeError(create.stderr or create.stdout)
        for batch in source.batches():
            rows = [[row[field.name] for field in batch.schema] for row in batch.to_pylist()]
            for statement in _insert_batches(table, batch.schema, rows):
                result = self._sqlcmd(statement)
                if result.returncode != 0:
                    raise RuntimeError(result.stderr or result.stdout)
        return 0

    def seed(self, table: str, source: TableSource) -> SeedStat:
        started = time.perf_counter()
        try:
            has_binary = any(pa.types.is_binary(field.type) for field in source.schema)
            bytes_written = self._seed_insert(table, source) if has_binary else self._seed_bulk(table, source)
            count = self._count(table)
            if count != source.rows:
                raise ValueError(f"mssql row count {count} != expected {source.rows}")
            return SeedStat(
                system="mssql",
                table=table,
                rows=count,
                bytes_written=bytes_written,
                duration_ms=int((time.perf_counter() - started) * 1000),
                status="ok",
            )
        except Exception as exc:
            return SeedStat(
                system="mssql",
                table=table,
                rows=0,
                bytes_written=0,
                duration_ms=int((time.perf_counter() - started) * 1000),
                status="error",
                error=self._error_text(exc),
            )

    def cleanup(self) -> list[CleanupStat]:
        result = subprocess.run(
            [self.runtime, "rm", "-f", self.container],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 0:
            return [
                CleanupStat("mssql_container", "remove", "failed", self._error_text(result.stderr or result.stdout))
            ]
        exists = subprocess.run(
            [self.runtime, "container", "exists", self.container],
            capture_output=True,
            text=True,
        )
        if exists.returncode == 0:
            return [CleanupStat("mssql_container", "remove", "failed", "container still exists")]
        return [CleanupStat("mssql_container", "remove", "ok")]
