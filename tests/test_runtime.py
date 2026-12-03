from pathlib import Path

import duckdb
import pyarrow as pa
import pytest

from dqdiff.config.models import RuntimeConfig
from dqdiff.errors import MemoryBudgetExceeded
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.memory_guard import MemoryGuard
from dqdiff.runtime.staging import StagingArea


def runtime(tmp_path: Path) -> RuntimeConfig:
    return RuntimeConfig(
        temp_dir=tmp_path / "temp",
        max_temp_bytes="1GB",
        threads=2,
        duckdb_memory_limit="40%",
    )


def test_session_configures_bounded_settings(tmp_path):
    with DuckDBSession(runtime(tmp_path)) as session:
        con = session.connection
        assert con.execute("SELECT current_setting('threads')").fetchone()[0] == 2
        assert con.execute("SELECT current_setting('temp_file_encryption')").fetchone()[0] is True
        assert (tmp_path / "temp").exists()


def test_memory_guard_raises_at_budget():
    guard = MemoryGuard(lambda: 701, limit_percent=70, total_bytes=1000)

    with pytest.raises(MemoryBudgetExceeded):
        guard.check()


def test_memory_guard_allows_at_budget():
    guard = MemoryGuard(lambda: 700, limit_percent=70, total_bytes=1000)

    guard.check()


def test_staging_roundtrip_and_delete(tmp_path):
    with DuckDBSession(runtime(tmp_path)) as session:
        staging = StagingArea(session, tmp_path / "stage", "0123456789abcdef0123456789abcdef")
        path = staging.write_reader("left", pa.table({"id": [1, 2]}).to_reader())

        rows = session.connection.execute(f"SELECT * FROM {staging.view_sql(path)}").fetchall()
        assert rows == [(1,), (2,)]

        with duckdb.connect() as fresh, pytest.raises(duckdb.Error):
            fresh.execute(f"SELECT * FROM read_parquet('{path.as_posix()}')").fetchall()

        staging.delete(path)
        assert not path.exists()


def test_write_sql_and_cleanup(tmp_path):
    with DuckDBSession(runtime(tmp_path)) as session:
        root = tmp_path / "stage"
        staging = StagingArea(session, root, "0123456789abcdef0123456789abcdef")
        path = staging.write_sql("right", "SELECT 2 AS id")

        assert session.connection.execute(f"SELECT * FROM {staging.view_sql(path)}").fetchall() == [
            (2,)
        ]
        staging.cleanup()
        assert not root.exists()
        staging.cleanup()
