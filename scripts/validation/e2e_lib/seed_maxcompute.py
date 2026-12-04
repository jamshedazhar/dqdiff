import contextlib
import datetime as dt
import time
from decimal import Decimal
from typing import Any

import pyarrow as pa

from e2e_lib.benchmark import CleanupStat, SeedStat
from e2e_lib.config import ConfigError, MaxComputeConfig
from e2e_lib.datasets import TableSource
from e2e_lib.schema import maxcompute_create_table_sql

PREFLIGHT_DDL = (
    "CREATE TABLE `{table}` ("
    "`tiny` TINYINT, `small` SMALLINT, `int_col` INT, `flag` BOOLEAN, "
    "`amount` DECIMAL(38,9), `text` STRING, `payload` BINARY, "
    "`event_date` DATE, `event_ts` TIMESTAMP)"
)
PREFLIGHT_INSERT = (
    "INSERT INTO `{table}` VALUES ("
    "1, 1, 1, TRUE, 1.000000000, 'x', UNHEX('00FF'), "
    "DATE '2026-12-01', TIMESTAMP '2026-12-01 00:00:00.123456')"
)


def maxcompute_record(value: object) -> object:
    if isinstance(value, (dt.datetime, dt.date, Decimal, bytes)):
        return value
    return value


def _reader_table(reader: Any) -> pa.Table:
    if hasattr(reader, "read_all"):
        return reader.read_all()
    if hasattr(reader, "to_arrow_table"):
        return reader.to_arrow_table()
    return pa.Table.from_batches(list(reader))


class MaxComputeSeeder:
    def __init__(
        self,
        config: MaxComputeConfig,
        credentials: dict[str, str],
        run_id: str,
        client: object | None = None,
    ) -> None:
        self.config = config
        self.credentials = credentials
        self.run_id = run_id
        self._client = client
        self._tables: set[str] = set()

    @property
    def client(self):
        if self._client is None:
            import odps

            self._client = odps.ODPS(
                access_id=self.credentials.get("access_key_id"),
                secret_access_key=self.credentials.get("access_key_secret"),
                project=self.config.project,
                endpoint=self.config.endpoint,
            )
        return self._client

    def table_name(self, base: str) -> str:
        return f"dqdiff_e2e_{self.run_id}_{base}"

    def _execute(self, sql: str) -> None:
        self.client.execute_sql(sql).wait_for_success()

    def _count(self, table: str) -> int:
        instance = self.client.execute_sql(f"SELECT count(*) AS n FROM `{table}`")
        instance.wait_for_success()
        reader = instance.open_reader(tunnel=True, limit=False, arrow=True)
        table_data = _reader_table(reader)
        return int(table_data["n"][0].as_py())

    def preflight(self) -> None:
        try:
            self._execute("SELECT 1")
        except Exception as exc:
            raise ConfigError(f"MaxCompute project {self.config.project!r} is not accessible: {exc}") from exc

    def preflight_types(self) -> None:
        table = self.table_name("preflight")
        try:
            self._execute(PREFLIGHT_DDL.format(table=table))
            self._execute(PREFLIGHT_INSERT.format(table=table))
            if self._count(table) != 1:
                raise ValueError("preflight count mismatch")
        except Exception as exc:
            raise ConfigError(
                f"MaxCompute type preflight failed for project {self.config.project!r}: {exc}. "
                "Ensure the project is accessible and uses V2.0 data types."
            ) from exc
        finally:
            with contextlib.suppress(Exception):
                self.client.delete_table(table)

    def prepare(self) -> None:
        return None

    def seed(self, table: str, source: TableSource) -> SeedStat:
        started = time.perf_counter()
        physical = self.table_name(table)
        try:
            self._execute(maxcompute_create_table_sql(physical, source.schema))
            self._tables.add(physical)
            target = self.client.get_table(physical)
            writer = target.open_writer()
            try:
                for batch in source.batches():
                    records = [
                        tuple(maxcompute_record(row[name]) for name in batch.schema.names) for row in batch.to_pylist()
                    ]
                    writer.write(records)
            finally:
                writer.close()
            count = self._count(physical)
            if count != source.rows:
                raise ValueError(f"maxcompute row count {count} != expected {source.rows}")
            return SeedStat(
                system="maxcompute",
                table=physical,
                rows=count,
                bytes_written=0,
                duration_ms=int((time.perf_counter() - started) * 1000),
                status="ok",
            )
        except Exception as exc:
            return SeedStat(
                system="maxcompute",
                table=physical,
                rows=0,
                bytes_written=0,
                duration_ms=int((time.perf_counter() - started) * 1000),
                status="error",
                error=str(exc),
            )

    def cleanup(self) -> list[CleanupStat]:
        stats = []
        for table in sorted(self._tables):
            try:
                self.client.delete_table(table)
                stats.append(CleanupStat(table, "drop_table", "ok"))
            except Exception as exc:
                stats.append(CleanupStat(table, "drop_table", "failed", str(exc)))
        return stats
