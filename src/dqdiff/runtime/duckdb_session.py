from pathlib import Path

import duckdb

from dqdiff.config.models import RuntimeConfig


def _literal(value: str | Path) -> str:
    return "'" + str(value).replace("'", "''") + "'"


class DuckDBSession:
    def __init__(self, runtime: RuntimeConfig) -> None:
        self.runtime = runtime
        self._connection: duckdb.DuckDBPyConnection | None = None

    @property
    def connection(self) -> duckdb.DuckDBPyConnection:
        if self._connection is None:
            self._configure()
        assert self._connection is not None
        return self._connection

    def _configure(self) -> None:
        temp_dir = self.runtime.temp_dir
        temp_dir.mkdir(parents=True, exist_ok=True)
        connection = duckdb.connect()
        try:
            connection.execute(f"SET memory_limit={_literal(self.runtime.duckdb_memory_limit)}")
            connection.execute(f"SET temp_directory={_literal(temp_dir.as_posix())}")
            connection.execute(
                f"SET max_temp_directory_size={_literal(self.runtime.max_temp_bytes)}"
            )
            connection.execute("SET temp_file_encryption=true")
            connection.execute(f"SET threads={self.runtime.threads}")
            connection.execute("SET preserve_insertion_order=false")
            connection.execute("SET TimeZone='UTC'")
        except Exception:
            connection.close()
            raise
        self._connection = connection

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def __enter__(self) -> "DuckDBSession":
        _ = self.connection
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
