import os
import time
from pathlib import Path

import duckdb
import pyarrow as pa
import pytest

from dqdiff.config.models import RuntimeConfig
from dqdiff.errors import CleanupError, MemoryBudgetExceeded
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.memory_guard import MemoryGuard
from dqdiff.runtime.paths import parse_size, sweep_staging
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


def test_memory_guard_tracks_peak_rss():
    values = iter([100, 500, 300])
    guard = MemoryGuard(lambda: next(values), limit_percent=70, total_bytes=1000)

    guard.check()
    guard.check()
    guard.check()

    assert guard.peak_rss_bytes == 500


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


def test_parse_size_units():
    assert parse_size("1") == 1
    assert parse_size("2KB") == 2048
    assert parse_size("3 GB") == 3 * 1024**3


def test_staging_budget_is_enforced(tmp_path):
    with DuckDBSession(runtime(tmp_path)) as session:
        staging = StagingArea(
            session,
            tmp_path / "stage",
            "0123456789abcdef0123456789abcdef",
            max_bytes=1,
        )
        with pytest.raises(MemoryBudgetExceeded):
            staging.write_sql("left", "SELECT * FROM range(10)")


def test_cleanup_failure_is_reported(tmp_path, monkeypatch):
    with DuckDBSession(runtime(tmp_path)) as session:
        staging = StagingArea(session, tmp_path / "stage", "0123456789abcdef0123456789abcdef")

        def fail(*args, **kwargs):
            raise OSError("locked")

        monkeypatch.setattr("dqdiff.runtime.staging.shutil.rmtree", fail)
        with pytest.raises(CleanupError):
            staging.cleanup()


def test_orphan_staging_directories_are_swept(tmp_path):
    parent = tmp_path / "temp" / "staging"
    (parent / "old_run").mkdir(parents=True)
    (parent / "keep_run").mkdir()
    (parent / "not-a-run!").mkdir()

    old = time.time() - 7200
    os.utime(parent / "old_run", (old, old))
    removed = sweep_staging(tmp_path / "temp", keep_run_id="keep_run")

    assert [path.name for path in removed] == ["old_run"]
    assert (parent / "keep_run").exists()
    assert (parent / "not-a-run!").exists()


def test_write_sql_and_cleanup(tmp_path):
    with DuckDBSession(runtime(tmp_path)) as session:
        root = tmp_path / "stage"
        staging = StagingArea(session, root, "0123456789abcdef0123456789abcdef")
        path = staging.write_sql("right", "SELECT 2 AS id")

        assert session.connection.execute(f"SELECT * FROM {staging.view_sql(path)}").fetchall() == [(2,)]
        staging.cleanup()
        assert not root.exists()
        staging.cleanup()
