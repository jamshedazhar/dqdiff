from abc import ABC, abstractmethod
from dataclasses import dataclass
from math import ceil

import pyarrow as pa

from dqdiff.config.models import CompareOptions, SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector
from dqdiff.errors import DqdiffError
from dqdiff.queries.generator import QueryGenerator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.staging import StagingArea


@dataclass(frozen=True)
class DiffSummary:
    identical: int
    different: int
    left_only: int
    right_only: int


@dataclass(frozen=True)
class DrilldownResult:
    identical: int = 0
    different: int = 0
    left_only: int = 0
    right_only: int = 0
    batches: int = 0


class DiffEngine(ABC):
    @abstractmethod
    def summarize(
        self,
        left_sql: str,
        right_sql: str,
        key: list[str],
        options: CompareOptions,
    ) -> DiffSummary: ...


class FakeDiffEngine(DiffEngine):
    def __init__(self, summary: DiffSummary) -> None:
        self.summary = summary
        self.calls: list[tuple[str, str, list[str]]] = []

    def summarize(
        self,
        left_sql: str,
        right_sql: str,
        key: list[str],
        options: CompareOptions,
    ) -> DiffSummary:
        self.calls.append((left_sql, right_sql, key))
        return self.summary


def _sql_string(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class DuckDiffEngine(DiffEngine):
    def __init__(self, session: DuckDBSession) -> None:
        self.session = session
        self._loaded = False

    def _load(self) -> None:
        if self._loaded:
            return
        try:
            self.session.connection.execute("LOAD duck_diff")
        except Exception as exc:
            raise DqdiffError(
                "duck_diff is not installed; run INSTALL duck_diff FROM community"
            ) from exc
        self._loaded = True

    def summarize(
        self,
        left_sql: str,
        right_sql: str,
        key: list[str],
        options: CompareOptions,
    ) -> DiffSummary:
        self._load()
        pk = _sql_string(key[0]) if len(key) == 1 else "[" + ", ".join(map(_sql_string, key)) + "]"
        query = (
            "SELECT n_identical, n_different, n_left_only, n_right_only "
            f"FROM table_diff_summary({_sql_string(left_sql)}, "
            f"{_sql_string(right_sql)}, pk := {pk})"
        )
        row = self.session.connection.execute(query).fetchall()[0]
        return DiffSummary(*(int(value) for value in row))


class Drilldown:
    def __init__(
        self,
        session: DuckDBSession,
        staging: StagingArea,
        engine: DiffEngine,
        generator: QueryGenerator,
        batch_size: int = 50_000,
    ) -> None:
        self.session = session
        self.staging = staging
        self.engine = engine
        self.generator = generator
        self.batch_size = batch_size

    def run(
        self,
        source: SourceRef,
        source_connector: Connector,
        destination: SourceRef,
        destination_connector: Connector,
        columns: list[ColumnInfo],
        key: list[str],
        different_keys: pa.Table,
        options: CompareOptions,
    ) -> DrilldownResult:
        if different_keys.num_rows == 0:
            return DrilldownResult()

        totals = DrilldownResult(batches=ceil(different_keys.num_rows / self.batch_size))
        connection = self.session.connection
        projection = [column.name for column in columns]
        for offset in range(0, different_keys.num_rows, self.batch_size):
            batch = different_keys.slice(offset, self.batch_size)
            raw_keys = batch.drop(["__key"])
            paths = []
            views = []
            try:
                paths.append(
                    self.staging.write_reader(
                        "drill_left",
                        source_connector.scan_by_keys(source, key, raw_keys, projection),
                    )
                )
                paths.append(
                    self.staging.write_reader(
                        "drill_right",
                        destination_connector.scan_by_keys(destination, key, raw_keys, projection),
                    )
                )
                for name, path in zip(("drill_left", "drill_right"), paths, strict=True):
                    connection.execute(
                        f'CREATE OR REPLACE VIEW "{name}" AS '
                        f"SELECT * FROM {self.staging.view_sql(path)}"
                    )
                    views.append(name)
                summary = self.engine.summarize("FROM drill_left", "FROM drill_right", key, options)
                totals = DrilldownResult(
                    identical=totals.identical + summary.identical,
                    different=totals.different + summary.different,
                    left_only=totals.left_only + summary.left_only,
                    right_only=totals.right_only + summary.right_only,
                    batches=totals.batches,
                )
            finally:
                for name in views:
                    connection.execute(f'DROP VIEW IF EXISTS "{name}"')
                for path in paths:
                    self.staging.delete(path)
        return totals
