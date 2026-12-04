from pathlib import Path

import duckdb
import pytest

from dqdiff.config.models import CompareOptions, RuntimeConfig
from dqdiff.engine.compare import DiffSummary, DuckDiffEngine
from dqdiff.runtime.duckdb_session import DuckDBSession


def _available() -> bool:
    connection = duckdb.connect()
    try:
        connection.execute("LOAD duck_diff")
        return True
    except Exception:
        return False
    finally:
        connection.close()


pytestmark = pytest.mark.skipif(not _available(), reason="duck_diff extension is not installed")


def test_real_default_options_summarize_a_mismatch(tmp_path: Path):
    session = DuckDBSession(RuntimeConfig(temp_dir=tmp_path / "temp"))
    try:
        connection = session.connection
        connection.execute("CREATE TABLE left_t(id INTEGER, name VARCHAR)")
        connection.execute("CREATE TABLE right_t(id INTEGER, name VARCHAR)")
        connection.execute("INSERT INTO left_t VALUES (1, 'a'), (2, 'b')")
        connection.execute("INSERT INTO right_t VALUES (1, 'a'), (2, 'c')")
        summary = DuckDiffEngine(session).summarize(
            "FROM left_t",
            "FROM right_t",
            ["id"],
            CompareOptions(),
        )
    finally:
        session.close()

    assert summary == DiffSummary(identical=1, different=1, left_only=0, right_only=0)


def test_summarize_can_upcast_when_allowed(tmp_path: Path):
    session = DuckDBSession(RuntimeConfig(temp_dir=tmp_path / "temp"))
    try:
        connection = session.connection
        connection.execute("SET TimeZone='UTC'")
        connection.execute("CREATE TABLE left_t(id INTEGER, ts TIMESTAMP)")
        connection.execute("CREATE TABLE right_t(id INTEGER, ts TIMESTAMPTZ)")
        connection.execute("INSERT INTO left_t VALUES (1, TIMESTAMP '2026-01-01 00:00:00')")
        connection.execute("INSERT INTO right_t VALUES (1, TIMESTAMPTZ '2026-01-01 00:00:00+00')")
        summary = DuckDiffEngine(session).summarize(
            "FROM left_t",
            "FROM right_t",
            ["id"],
            CompareOptions(require_matching_columns=False, upcast_types=True),
        )
    finally:
        session.close()

    assert summary == DiffSummary(identical=1, different=0, left_only=0, right_only=0)
