import pyarrow as pa
import pytest

from dqdiff.config.models import SourceRef
from dqdiff.connectors.base import ColumnInfo, Partition
from dqdiff.connectors.fake import FakeConnector
from dqdiff.connectors.maxcompute.dialect import MaxComputeDialect
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.errors import ChunkPlanningError
from dqdiff.planner.chunks import min_max, plan_chunks, relation_sql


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

    assert any(predicate.op == "IS NULL" for chunk in chunks for predicate in chunk.predicates)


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
        source(),
        left,
        source(),
        right,
        key=["region", "id"],
        chunk_by=None,
        max_rows=3,
        source_columns=left.get_columns(source()),
        destination_columns=right.get_columns(source()),
    )

    assert any(
        len(chunk.predicates) >= 2
        and chunk.predicates[0].op == "="
        and chunk.predicates[1].op in {">=", "<=", "<", ">"}
        for chunk in chunks
    )


def test_distinct_values_combines_where_with_not_null_clause():
    from dqdiff.planner.chunks import distinct_values

    class Recorder(FakeConnector):
        def __init__(self):
            super().__init__({"t": pa.table({"region": ["A"]})})
            self.queries = []

        def execute_arrow(self, sql):
            self.queries.append(sql)
            return pa.table({"value": ["A"]}).to_reader()

    recorder = Recorder()
    ref = SourceRef(connection="fake", table="t", where="id > 0")

    assert distinct_values([(recorder, ref, [ColumnInfo("region", "VARCHAR")], DuckDBDialect())], "region") == ["A"]
    assert recorder.queries[0].count(" WHERE ") == 1
    assert "WHERE (id > 0) AND" in recorder.queries[0]


def test_planner_uses_connector_dialect_and_schema():
    class Recorder(FakeConnector):
        def __init__(self):
            super().__init__({"orders": pa.table({"id": [1]})})
            self.queries = []

        def execute_arrow(self, sql):
            self.queries.append(sql)
            return pa.table({"lo": [1], "hi": [10]}).to_reader()

    recorder = Recorder()
    ref = SourceRef(connection="mc", database="sales", table="orders")

    assert relation_sql(ref, MaxComputeDialect()) == "`sales`.`orders`"
    assert min_max([(recorder, ref, [ColumnInfo("id", "BIGINT")], MaxComputeDialect())], "id") == (
        "1",
        "10",
    )
    assert "`sales`.`orders`" in recorder.queries[0]
    assert "min(`id`)" in recorder.queries[0]


def test_planner_qualifies_attached_catalog():
    class CatalogRecorder(FakeConnector):
        catalog_prefix = "glue_cat"

        def __init__(self):
            super().__init__({"orders": pa.table({"id": [1]})})
            self.queries = []

        def execute_arrow(self, sql):
            self.queries.append(sql)
            return pa.table({"lo": [1], "hi": [10]}).to_reader()

    recorder = CatalogRecorder()
    ref = SourceRef(connection="glue", database="sales", table="orders")

    assert relation_sql(ref, DuckDBDialect(), catalog="glue_cat") == '"glue_cat"."sales"."orders"'
    assert min_max([(recorder, ref, [ColumnInfo("id", "BIGINT")], DuckDBDialect())], "id") == (
        "1",
        "10",
    )
    assert 'FROM "glue_cat"."sales"."orders"' in recorder.queries[0]


class NoEstimateFake(FakeConnector):
    def estimate_rows(self, ref):
        return None


def test_keyless_small_table_gets_a_bounded_fallback_chunk():
    rows = {"id": list(range(5)), "name": ["x"] * 5}
    left = NoEstimateFake({"t": pa.table(rows)})
    right = NoEstimateFake({"t": pa.table(rows)})

    chunks = plan_chunks(source(), left, source(), right, key=None, chunk_by=None, max_rows=10)

    assert len(chunks) == 1
    assert chunks[0].predicates == ()


def test_keyless_large_table_without_estimate_fails_closed():
    rows = {"id": list(range(100)), "name": ["x"] * 100}
    left = NoEstimateFake({"t": pa.table(rows)})
    right = NoEstimateFake({"t": pa.table(rows)})

    with pytest.raises(ChunkPlanningError):
        plan_chunks(source(), left, source(), right, key=None, chunk_by=None, max_rows=10)


def test_single_chunk_bypasses_key_splitting():
    rows = {"id": list(range(10)), "name": ["x"] * 10}
    left = fake(rows)
    right = fake(rows)

    chunks = plan_chunks(
        source(),
        left,
        source(),
        right,
        key=["id"],
        chunk_by=None,
        max_rows=1,
        single_chunk=True,
    )

    assert len(chunks) == 1
    assert chunks[0].predicates == ()


def test_large_partition_is_split_by_key():
    rows = {"dt": ["2026-12-01"] * 100, "id": list(range(100))}
    left = FakeConnector({"t": pa.table(rows)}, {"t": [Partition({"dt": "2026-12-01"})]})
    right = FakeConnector({"t": pa.table(rows)}, {"t": [Partition({"dt": "2026-12-01"})]})

    chunks = plan_chunks(
        source(),
        left,
        source(),
        right,
        key=["id"],
        chunk_by="dt",
        max_rows=10,
        source_columns=left.get_columns(source()),
        destination_columns=right.get_columns(source()),
    )

    planned = [
        chunk
        for chunk in chunks
        if any(predicate.column == "dt" and predicate.op == "=" for predicate in chunk.predicates)
    ]
    assert len(planned) > 1
    assert all(
        any(predicate.column == "dt" and predicate.op == "=" for predicate in chunk.predicates) for chunk in planned
    )


def test_chunk_ids_are_unique():
    left = fake({"id": list(range(1, 31))})
    right = fake({"id": list(range(1, 31))})

    chunks = plan_chunks(source(), left, source(), right, key=["id"], chunk_by=None, max_rows=5)

    assert len({chunk.id for chunk in chunks}) == len(chunks)


def test_binary_key_fails_closed_without_single_chunk():
    rows = {"id": [b"a", b"b"], "name": ["a", "b"]}
    left = FakeConnector({"t": pa.table({"id": pa.array(rows["id"], pa.binary()), "name": rows["name"]})})
    right = FakeConnector({"t": pa.table({"id": pa.array(rows["id"], pa.binary()), "name": rows["name"]})})

    with pytest.raises(ChunkPlanningError):
        plan_chunks(
            source(),
            left,
            source(),
            right,
            key=["id"],
            chunk_by=None,
            max_rows=1,
            source_columns=left.get_columns(source()),
            destination_columns=right.get_columns(source()),
        )


def test_planner_applies_where_to_min_max():
    rows = {"id": [1, 2, 3], "name": ["a", "b", "c"]}
    left = fake(rows)
    ref = SourceRef(connection="fake", table="t", where="id > 1")

    assert min_max([(left, ref, left.get_columns(ref), None)], "id") == ("2", "3")
