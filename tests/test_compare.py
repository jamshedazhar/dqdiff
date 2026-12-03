from pathlib import Path

import pyarrow as pa

from dqdiff.config.models import CompareOptions, RuntimeConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.fake import FakeConnector
from dqdiff.engine.compare import DiffSummary, Drilldown, FakeDiffEngine, _diff_options
from dqdiff.queries.generator import QueryGenerator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.staging import StagingArea


def columns():
    return [ColumnInfo("id", "INTEGER"), ColumnInfo("name", "VARCHAR")]


def ref() -> SourceRef:
    return SourceRef(connection="fake", table="t")


def setup(tmp_path: Path, different_keys: pa.Table, batch_size: int = 10):
    left = FakeConnector({"t": pa.table({"id": [1, 2, 3], "name": ["a", "b", "c"]})})
    right = FakeConnector({"t": pa.table({"id": [1, 2, 3], "name": ["a", "x", "y"]})})
    session = DuckDBSession(RuntimeConfig(temp_dir=tmp_path / "temp"))
    staging = StagingArea(session, tmp_path / "stage", "0123456789abcdef0123456789abcdef")
    engine = FakeDiffEngine(DiffSummary(identical=0, different=1, left_only=0, right_only=0))
    drilldown = Drilldown(
        session=session,
        staging=staging,
        engine=engine,
        generator=QueryGenerator(),
        batch_size=batch_size,
    )
    result = drilldown.run(
        ref(),
        left,
        ref(),
        right,
        columns(),
        ["id"],
        different_keys,
        CompareOptions(),
    )
    return result, engine, staging


def keys(*ids: int) -> pa.Table:
    return pa.table({"__key": [f"k{value}" for value in ids], "id": list(ids)})


def test_drilldown_uses_only_different_keys(tmp_path):
    result, engine, _ = setup(tmp_path, keys(1))

    assert result.batches == 1
    assert result.different == 1
    assert len(engine.calls) == 1


def test_drilldown_batches_large_key_sets(tmp_path):
    result, engine, _ = setup(tmp_path, keys(1, 2, 3), batch_size=2)

    assert result.batches == 2
    assert len(engine.calls) == 2


def test_drilldown_cleans_staging(tmp_path):
    _, _, staging = setup(tmp_path, keys(1))

    assert not list(staging.root.glob("*.parquet"))


def test_diff_options_forward_compare_contract():
    options = CompareOptions(
        numeric_tolerance=0.01,
        timestamp_precision="millisecond",
        null_equals_empty=True,
        columns=["amount"],
        ignore=["ingest_ts"],
        context=["order_id"],
    )

    params = _diff_options(options)

    assert "upcast_types := true" not in params
    assert "numeric_tolerance := 0.01" in params
    assert "timestamp_precision := 'millisecond'" in params
    assert "null_equals_empty := true" in params
    assert "columns := ['amount']" in params
    assert "ignore := ['ingest_ts']" in params
    assert "context := ['order_id']" in params


def test_upcast_types_requires_matching_columns_to_be_off():
    options = CompareOptions(require_matching_columns=False, upcast_types=True)

    params = _diff_options(options)

    assert "require_matching_columns := false" in params
    assert "upcast_types := true" in params


def test_drilldown_handles_no_keys(tmp_path):
    result, engine, _ = setup(tmp_path, pa.table({"__key": [], "id": []}))

    assert result.batches == 0
    assert result.different == 0
    assert engine.calls == []
