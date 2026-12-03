import re
import shutil
from pathlib import Path

import pyarrow as pa

from dqdiff.errors import CleanupError, MemoryBudgetExceeded
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.memory_guard import MemoryGuard, guard_reader

KEY_NAME = "stage_key"


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class StagingArea:
    def __init__(
        self,
        session: DuckDBSession,
        root: Path,
        key: str,
        max_bytes: int | None = None,
    ) -> None:
        if len(key) not in {16, 24, 32}:
            raise ValueError("Parquet key must be 16, 24, or 32 characters")
        self.session = session
        self.root = root
        self.max_bytes = max_bytes
        self.root.mkdir(parents=True, exist_ok=True)
        self.bytes_written = sum(path.stat().st_size for path in self.root.glob("*.parquet"))
        self.total_bytes_written = self.bytes_written
        self.session.connection.execute(
            f"PRAGMA add_parquet_key({_literal(KEY_NAME)}, {_literal(key)})"
        )

    def _path(self, name: str) -> Path:
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
        return self.root / f"{safe}.parquet"

    def _copy(self, select_sql: str, path: Path) -> Path:
        if path.exists():
            self.bytes_written -= path.stat().st_size
            path.unlink()
        self.session.connection.execute(
            f"COPY ({select_sql}) TO {_literal(path.as_posix())} "
            f"(FORMAT parquet, COMPRESSION zstd, "
            f"ENCRYPTION_CONFIG {{footer_key: {_literal(KEY_NAME)}}})"
        )
        size = path.stat().st_size
        self.bytes_written += size
        self.total_bytes_written += size
        if self.max_bytes is not None and self.bytes_written > self.max_bytes:
            raise MemoryBudgetExceeded(
                f"staging used {self.bytes_written} bytes, budget is {self.max_bytes} bytes"
            )
        return path

    def write_sql(self, name: str, sql: str) -> Path:
        return self._copy(sql, self._path(name))

    def write_reader(
        self,
        name: str,
        reader: pa.RecordBatchReader,
        guard: MemoryGuard | None = None,
    ) -> Path:
        view = f"staging_{re.sub(r'[^A-Za-z0-9_]+', '_', name)}"
        connection = self.session.connection
        connection.register(view, guard_reader(reader, guard))
        try:
            return self._copy(f'SELECT * FROM "{view}"', self._path(name))
        finally:
            connection.unregister(view)

    def view_sql(self, path: Path) -> str:
        return (
            f"read_parquet({_literal(path.as_posix())}, "
            f"encryption_config = {{footer_key: {_literal(KEY_NAME)}}})"
        )

    def delete(self, path: Path) -> None:
        if path.exists():
            self.bytes_written -= path.stat().st_size
            path.unlink(missing_ok=True)

    def cleanup(self) -> None:
        try:
            shutil.rmtree(self.root)
        except FileNotFoundError:
            return
        except OSError as exc:
            raise CleanupError(f"could not remove staging directory {self.root}") from exc
        if self.root.exists():
            raise CleanupError(f"staging directory still exists after cleanup: {self.root}")
