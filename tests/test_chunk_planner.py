import pyarrow as pa
import pytest

from dqdiff.config.models import SourceRef
from dqdiff.connectors.base import Partition
from dqdiff.connectors.fake import FakeConnector
from dqdiff.errors import ChunkPlanningError
from dqdiff.planner.chunks import plan_chunks


def source(table: str = "t") -> SourceRef:
    return SourceRef(connection="fake", table=table)


def fake(rows, partitions=None):
    return FakeConnector({"t": pa.table(rows)}, partitions)


def test_union_of_partitions_includes_destination_only():
    left = fake({"dt": ["a"], "id": [1]}, {"t": [Partition({"dt": "a"})]})
    right = fake({"dt": ["b"], "id": [2]}, {"t": [Partition({"dt": "b"})]})

    chunks = plan_chunks(source(), left, source(), right, key=["id"], chunk_by="dt", max_rows=100)

    values = {chunk.predicates[0].value for chunk in chunks if chunk.predicates[0].value}
    assert values == {"a", "b"}


def test_null_chunk_is_added_for_nullable_chunk_column():
    left = fake({"dt": ["a"], "id": [1]}, {"t": [Partition({"dt": "a"})]})
    right = fake({"dt": ["a"], "id": [1]}, {"t": [Partition({"dt": "a"})]})

    chunks = plan_chunks(source(), left, source(), right, key=["id"], chunk_by="dt", max_rows=100)

    assert any(chunk.predicates[0].op == "IS NULL" for chunk in chunks)


def test_small_keyless_table_is_one_chunk():
    left = fake({"id": [1, 2], "name": ["a", "b"]})
    right = fake({"id": [1, 2], "name": ["a", "b"]})

    chunks = plan_chunks(source(), left, source(), right, key=None, chunk_by=None, max_rows=100)

    assert len(chunks) == 1
    assert chunks[0].predicates == ()


def test_large_keyless_table_fails_closed():
    left = fake({"id": list(range(100))})
    right = fake({"id": list(range(100))})

    with pytest.raises(ChunkPlanningError):
        plan_chunks(source(), left, source(), right, key=None, chunk_by=None, max_rows=10)


def test_numeric_key_splits_into_ranges():
    left = fake({"id": list(range(1, 101))})
    right = fake({"id": list(range(1, 101))})

    chunks = plan_chunks(source(), left, source(), right, key=["id"], chunk_by=None, max_rows=20)

    assert len(chunks) > 1
    assert all(chunk.predicates for chunk in chunks)


def test_composite_key_recurses_when_first_column_is_small():
    rows = {"region": ["A"] * 10 + ["B"] * 10, "id": list(range(20))}
    left = fake(rows)
    right = fake(rows)

    chunks = plan_chunks(
        source(), left, source(), right, key=["region", "id"], chunk_by=None, max_rows=3
    )

    assert any(
        len(chunk.predicates) >= 2
        and chunk.predicates[0].op == "="
        and chunk.predicates[1].op in {">=", "<=", "<", ">"}
        for chunk in chunks
    )


def test_chunk_ids_are_unique():
    left = fake({"id": list(range(1, 31))})
    right = fake({"id": list(range(1, 31))})

    chunks = plan_chunks(source(), left, source(), right, key=["id"], chunk_by=None, max_rows=5)

    assert len({chunk.id for chunk in chunks}) == len(chunks)
