import sys
import threading
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from typing import Any, TextIO

import pyarrow as pa

from dqdiff.config.models import SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition
from dqdiff.security.redact import redact_sql

_CONSOLE_LOCK = threading.Lock()


def _one_line(sql: str) -> str:
    return " ".join(sql.split())


class TimedReader:
    def __init__(self, reader: pa.RecordBatchReader, on_done: Callable[[int], None]) -> None:
        self._reader = reader
        self._on_done = on_done
        self._rows = 0
        self._done = False

    @property
    def schema(self) -> pa.Schema:
        return self._reader.schema

    def read_all(self) -> pa.Table:
        try:
            table = self._reader.read_all()
            self._rows = table.num_rows
            return table
        finally:
            self._finish()

    def __iter__(self) -> Iterator[pa.RecordBatch]:
        try:
            for batch in self._reader:
                self._rows += batch.num_rows
                yield batch
        finally:
            self._finish()

    def close(self) -> None:
        try:
            self._reader.close()
        finally:
            self._finish()

    def _finish(self) -> None:
        if self._done:
            return
        self._done = True
        self._on_done(self._rows)


class QueryLoggingConnector(Connector):
    def __init__(
        self,
        connector: Connector,
        label: str,
        secrets: Mapping[str, object] | None = None,
        stream: TextIO | None = None,
        max_sql_chars: int = 320,
    ) -> None:
        self.connector = connector
        self.label = label
        self.secrets = secrets or {}
        self.stream = stream if stream is not None else sys.stderr
        self.max_sql_chars = max_sql_chars

    @property
    def catalog_prefix(self) -> str | None:
        return self.connector.catalog_prefix

    def _emit(self, message: str) -> None:
        with _CONSOLE_LOCK:
            print(f"[query] {message}", file=self.stream, flush=True)

    def _redact(self, sql: str) -> str:
        text = _one_line(redact_sql(sql, self.secrets))
        if len(text) <= self.max_sql_chars:
            return text
        return f"{text[: self.max_sql_chars]}... (truncated, {len(text)} chars)"

    def connect(self) -> None:
        self.connector.connect()

    def close(self) -> None:
        self.connector.close()

    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]:
        started = time.perf_counter()
        columns = self.connector.get_columns(ref)
        elapsed = int((time.perf_counter() - started) * 1000)
        label = self._redact(ref.table or ref.query or "")
        self._emit(f"{self.label} schema table={label} columns={len(columns)} elapsed_ms={elapsed}")
        return columns

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        started = time.perf_counter()
        partitions = self.connector.list_partitions(ref)
        elapsed = int((time.perf_counter() - started) * 1000)
        label = self._redact(ref.table or ref.query or "")
        self._emit(f"{self.label} list_partitions table={label} count={len(partitions)} elapsed_ms={elapsed}")
        return partitions

    def estimate_rows(self, ref: SourceRef) -> int | None:
        started = time.perf_counter()
        rows = self.connector.estimate_rows(ref)
        elapsed = int((time.perf_counter() - started) * 1000)
        label = self._redact(ref.table or ref.query or "")
        self._emit(f"{self.label} estimate_rows table={label} rows={rows} elapsed_ms={elapsed}")
        return rows

    def execute_arrow(self, sql: str) -> pa.RecordBatchReader:
        started = time.perf_counter()
        self._emit(f"{self.label} start sql={self._redact(sql)}")
        try:
            reader = self.connector.execute_arrow(sql)
        except Exception as exc:
            elapsed = int((time.perf_counter() - started) * 1000)
            self._emit(f"{self.label} error elapsed_ms={elapsed} error={self._redact(str(exc))}")
            raise
        return TimedReader(reader, lambda rows: self._done(started, rows))

    def scan_by_keys(
        self,
        ref: SourceRef,
        key_columns: Sequence[str],
        keys: pa.Table,
        columns: Sequence[str],
    ) -> pa.RecordBatchReader:
        started = time.perf_counter()
        projection = ",".join(columns)
        self._emit(
            f"{self.label} scan_by_keys start keys={keys.num_rows} "
            f"key_columns={','.join(key_columns)} columns={projection}"
        )
        try:
            reader = self.connector.scan_by_keys(ref, key_columns, keys, columns)
        except Exception as exc:
            elapsed = int((time.perf_counter() - started) * 1000)
            self._emit(f"{self.label} scan_by_keys error elapsed_ms={elapsed} error={self._redact(str(exc))}")
            raise
        return TimedReader(reader, lambda rows: self._done(started, rows, action="scan_by_keys"))

    def _done(self, started: float, rows: int, action: str = "") -> None:
        elapsed = int((time.perf_counter() - started) * 1000)
        suffix = f" {action}" if action else ""
        self._emit(f"{self.label}{suffix} done rows={rows} elapsed_ms={elapsed}")

    def __getattr__(self, name: str) -> Any:
        return getattr(self.connector, name)
