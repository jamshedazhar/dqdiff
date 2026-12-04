from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass

import pyarrow as pa

from dqdiff.config.models import CompareOptions, SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector
from dqdiff.errors import DqdiffError
from dqdiff.queries.generator import QueryGenerator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.memory_guard import MemoryGuard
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


def _sql_list(values: list[str]) -> str:
    return "[" + ", ".join(_sql_string(value) for value in values) + "]"


def _diff_options(options: CompareOptions) -> list[str]:
    params = []
    if not options.require_matching_columns:
        params.append("require_matching_columns := false")
        if options.upcast_types:
            params.append("upcast_types := true")
    if options.numeric_tolerance is not None:
        params.append(f"numeric_tolerance := {options.numeric_tolerance!r}")
    if options.timestamp_precision:
        params.append(f"timestamp_precision := {_sql_string(options.timestamp_precision)}")
    if options.null_equals_empty:
        params.append("null_equals_empty := true")
    if options.columns:
        params.append(f"columns := {_sql_list(options.columns)}")
    if options.ignore:
        params.append(f"ignore := {_sql_list(options.ignore)}")
    if options.context:
        params.append(f"context := {_sql_list(options.context)}")
    return params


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
        params = ", ".join([f"pk := {pk}", *_diff_options(options)])
        query = (
            "SELECT n_identical, n_different, n_left_only, n_right_only "
            f"FROM table_diff_summary({_sql_string(left_sql)}, "
            f"{_sql_string(right_sql)}, {params})"
        )
        row = self.session.connection.execute(query).fetchall()[0]
        return DiffSummary(*(int(value) for value in row))


def _batches(
    different_keys: pa.Table | pa.RecordBatchReader,
    batch_size: int,
) -> Iterator[pa.Table]:
    if isinstance(different_keys, pa.RecordBatchReader):
        for batch in different_keys:
            table = pa.Table.from_batches([batch])
            for offset in range(0, table.num_rows, batch_size):
                yield table.slice(offset, batch_size)
        return
    for offset in range(0, different_keys.num_rows, batch_size):
        yield different_keys.slice(offset, batch_size)


class Drilldown:
    def __init__(
        self,
        session: DuckDBSession,
        staging: StagingArea,
        engine: DiffEngine,
        generator: QueryGenerator,
        batch_size: int = 50_000,
        guard: MemoryGuard | None = None,
    ) -> None:
        self.session = session
        self.staging = staging
        self.engine = engine
        self.generator = generator
        self.batch_size = batch_size
        self.guard = guard

    def run(
        self,
        source: SourceRef,
        source_connector: Connector,
        destination: SourceRef,
        destination_connector: Connector,
        columns: list[ColumnInfo],
        key: list[str],
        different_keys: pa.Table | pa.RecordBatchReader,
        options: CompareOptions,
        destination_columns: list[ColumnInfo] | None = None,
    ) -> DrilldownResult:
        destination_columns = destination_columns or columns
        source_key_names = [c.name for c in columns if c.name in set(key)]
        target_key_names = [c.name for c in destination_columns if c.name in set(key)]
        source_keys = [c.physical for c in columns if c.name in set(key)]
        target_keys = [c.physical for c in destination_columns if c.name in set(key)]
        source_projection = [column.physical for column in columns]
        target_projection = [column.physical for column in destination_columns]
        totals = DrilldownResult()
        connection = self.session.connection
        for batch in _batches(different_keys, self.batch_size):
            if batch.num_rows == 0:
                continue
            batches = totals.batches + 1
            raw_keys = batch.drop(["__key"])
            source_key_table = raw_keys.select(source_key_names).rename_columns(source_keys)
            target_key_table = raw_keys.select(target_key_names).rename_columns(target_keys)
            paths = []
            views = []
            try:
                paths.append(
                    self.staging.write_reader(
                        "drill_left",
                        source_connector.scan_by_keys(
                            source, source_keys, source_key_table, source_projection
                        ),
                        guard=self.guard,
                    )
                )
                paths.append(
                    self.staging.write_reader(
                        "drill_right",
                        destination_connector.scan_by_keys(
                            destination, target_keys, target_key_table, target_projection
                        ),
                        guard=self.guard,
                    )
                )
                for name, path, side_columns in zip(
                    ("drill_left", "drill_right"),
                    paths,
                    (columns, destination_columns),
                    strict=True,
                ):
                    projection = ", ".join(
                        f'CAST("{column.physical}" AS {column.type_name}) AS "{column.name}"'
                        for column in side_columns
                    )
                    connection.execute(
                        f'CREATE OR REPLACE VIEW "{name}" AS '
                        f"SELECT {projection} FROM {self.staging.view_sql(path)}"
                    )
                    views.append(name)
                summary = self.engine.summarize("FROM drill_left", "FROM drill_right", key, options)
                totals = DrilldownResult(
                    identical=totals.identical + summary.identical,
                    different=totals.different + summary.different,
                    left_only=totals.left_only + summary.left_only,
                    right_only=totals.right_only + summary.right_only,
                    batches=batches,
                )
            finally:
                for name in views:
                    connection.execute(f'DROP VIEW IF EXISTS "{name}"')
                for path in paths:
                    self.staging.delete(path)
        return totals
