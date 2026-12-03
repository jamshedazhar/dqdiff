import re
import shutil
from pathlib import Path

import pyarrow as pa

from dqdiff.runtime.duckdb_session import DuckDBSession

KEY_NAME = "stage_key"


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class StagingArea:
    def __init__(self, session: DuckDBSession, root: Path, key: str) -> None:
        if len(key) not in {16, 24, 32}:
            raise ValueError("Parquet key must be 16, 24, or 32 characters")
        self.session = session
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.session.connection.execute(
            f"PRAGMA add_parquet_key({_literal(KEY_NAME)}, {_literal(key)})"
        )

    def _path(self, name: str) -> Path:
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
        return self.root / f"{safe}.parquet"

    def _copy(self, select_sql: str, path: Path) -> Path:
        if path.exists():
            path.unlink()
        self.session.connection.execute(
            f"COPY ({select_sql}) TO {_literal(path.as_posix())} "
            f"(FORMAT parquet, COMPRESSION zstd, "
            f"ENCRYPTION_CONFIG {{footer_key: {_literal(KEY_NAME)}}})"
        )
        return path

    def write_sql(self, name: str, sql: str) -> Path:
        return self._copy(sql, self._path(name))

    def write_reader(self, name: str, reader: pa.RecordBatchReader) -> Path:
        view = f"staging_{re.sub(r'[^A-Za-z0-9_]+', '_', name)}"
        connection = self.session.connection
        connection.register(view, reader)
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
        path.unlink(missing_ok=True)

    def cleanup(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)
