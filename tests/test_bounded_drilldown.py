from pathlib import Path

import pyarrow as pa

from dqdiff.config.models import CompareOptions, RuntimeConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.fake import FakeConnector
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.engine.compare import DiffSummary, Drilldown, FakeDiffEngine
from dqdiff.engine.fingerprint import FingerprintEngine
from dqdiff.planner.chunks import Chunk
from dqdiff.queries.generator import QueryGenerator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.staging import StagingArea


def ref() -> SourceRef:
    return SourceRef(connection="fake", table="t")


def columns() -> list[ColumnInfo]:
    return [ColumnInfo("id", "INTEGER"), ColumnInfo("name", "VARCHAR")]


def session(tmp_path: Path) -> DuckDBSession:
    return DuckDBSession(RuntimeConfig(temp_dir=tmp_path / "temp"))


def fingerprint(tmp_path: Path, left_rows, right_rows, *, exact=False, **kwargs):
    active = session(tmp_path)
    staging = StagingArea(active, tmp_path / "stage", "0123456789abcdef0123456789abcdef")
    engine = FingerprintEngine(QueryGenerator(), staging, active, segment_prepass=False, **kwargs)
    try:
        return engine.run(
            ref(),
            FakeConnector({"t": pa.table(left_rows)}),
            ref(),
            FakeConnector({"t": pa.table(right_rows)}),
            columns(),
            ["id"],
            Chunk("c1", ()),
            DuckDBDialect(),
            "md5",
            exact=exact,
        )
    finally:
        active.close()


def test_different_keys_are_capped(tmp_path):
    result = fingerprint(
        tmp_path,
        {"id": [1, 2, 3, 4], "name": ["a", "b", "c", "d"]},
        {"id": [1, 2, 3, 4], "name": ["w", "x", "y", "z"]},
        max_different_keys=2,
    )

    assert result.different == 4
    assert result.different_keys is not None
    assert result.different_keys.num_rows == 2
    assert result.different_keys_truncated is True


def test_exact_mode_returns_all_keys_even_when_clean(tmp_path):
    result = fingerprint(
        tmp_path,
        {"id": [1, 2], "name": ["a", "b"]},
        {"id": [1, 2], "name": ["a", "b"]},
        exact=True,
    )

    assert result.status == "clean"
    assert result.different_keys is not None
    assert result.different_keys.num_rows == 2


def test_drilldown_batches_a_record_batch_reader(tmp_path):
    active = session(tmp_path)
    staging = StagingArea(active, tmp_path / "stage", "0123456789abcdef0123456789abcdef")
    left = FakeConnector({"t": pa.table({"id": [1, 2, 3], "name": ["a", "b", "c"]})})
    right = FakeConnector({"t": pa.table({"id": [1, 2, 3], "name": ["a", "x", "y"]})})
    table = pa.table({"__key": ["k1", "k2", "k3"], "id": [1, 2, 3]})
    reader = pa.RecordBatchReader.from_batches(table.schema, table.to_batches())
    engine = FakeDiffEngine(DiffSummary(identical=1, different=1, left_only=0, right_only=0))
    drilldown = Drilldown(active, staging, engine, QueryGenerator(), batch_size=2)
    try:
        result = drilldown.run(
            ref(),
            left,
            ref(),
            right,
            columns(),
            ["id"],
            reader,
            CompareOptions(),
        )
    finally:
        active.close()

    assert result.batches == 2
    assert result.different == 2
    assert len(engine.calls) == 2
