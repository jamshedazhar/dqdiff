from pathlib import Path

import pyarrow as pa

from dqdiff.config.models import RuntimeConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.fake import FakeConnector
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.engine.fingerprint import ChunkFingerprint, FingerprintEngine
from dqdiff.planner.chunks import Chunk
from dqdiff.queries.generator import QueryGenerator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.staging import StagingArea


def columns():
    return [ColumnInfo("id", "INTEGER"), ColumnInfo("name", "VARCHAR")]


def ref() -> SourceRef:
    return SourceRef(connection="fake", table="t")


def run(tmp_path: Path, left_rows, right_rows, key=("id",)):
    left = FakeConnector({"t": pa.table(left_rows)})
    right = FakeConnector({"t": pa.table(right_rows)})
    session = DuckDBSession(RuntimeConfig(temp_dir=tmp_path / "temp"))
    staging = StagingArea(session, tmp_path / "stage", "0123456789abcdef0123456789abcdef")
    engine = FingerprintEngine(QueryGenerator(), staging, session)
    try:
        return engine.run(
            ref(),
            left,
            ref(),
            right,
            columns(),
            list(key) if key else None,
            Chunk("c1", ()),
            DuckDBDialect(),
            "md5",
        )
    finally:
        session.close()


def test_identical_chunks_are_clean(tmp_path):
    result = run(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [1, 2], "name": ["a", "b"]},
    )

    assert isinstance(result, ChunkFingerprint)
    assert result.status == "clean"
    assert result.identical == 2
    assert result.different_keys is None
    assert not list((tmp_path / "stage").glob("*.parquet"))


def test_changed_value_is_mismatch(tmp_path):
    result = run(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [1, 2], "name": ["a", "c"]},
    )

    assert result.status == "mismatch"
    assert result.different == 1
    assert result.different_keys is not None
    assert result.different_keys.num_rows == 1


def test_one_sided_keys_are_counted(tmp_path):
    result = run(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [2, 3], "name": ["b", "c"]},
    )

    assert result.left_only == 1
    assert result.right_only == 1


def test_duplicate_keys_fail_before_duck_diff(tmp_path):
    result = run(
        tmp_path,
        {"id": [1, 1], "name": ["a", "b"]},
        {"id": [1], "name": ["a"]},
    )

    assert result.status == "mismatch"
    assert result.duplicate_keys > 0
    assert result.different_keys is None


def test_keyless_uses_hash_multiset(tmp_path):
    result = run(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [1, 2], "name": ["a", "c"]},
        key=None,
    )

    assert result.status == "mismatch"
    assert result.keyless is True
    assert result.different_keys is None
