import pyarrow as pa
import pyarrow.compute as pc


def test_edge_dataset_covers_scalar_types_and_variants():
    from e2e_lib.datasets import EdgeDataset

    dataset = EdgeDataset(light_rows=100)
    try:
        sources = dataset.table_sources(include_volume=False)
        assert set(sources) == {
            "e2e_edge_types",
            "e2e_edge_types_bad",
            "e2e_edge_types_schema",
            "e2e_edge_types_dup",
            "e2e_edge_types_renamed",
        }
        base = pa.Table.from_batches(list(sources["e2e_edge_types"].batches()))
        assert base.num_rows == 100
        assert set(base.column_names) >= {
            "id",
            "part",
            "flag",
            "int_col",
            "big_col",
            "amount",
            "ratio",
            "name",
            "notes",
            "payload",
            "event_date",
            "event_ts",
        }
        assert pa.types.is_boolean(base.schema.field("flag").type)
        assert pa.types.is_decimal(base.schema.field("amount").type)
        assert pa.types.is_binary(base.schema.field("payload").type)
        assert pa.types.is_timestamp(base.schema.field("event_ts").type)
        assert base["name"].to_pylist()[0] == "héllo-世界"
        assert base["payload"].to_pylist()[0] == b"\x00\xff"
        assert base["amount"].to_pylist()[0] is not None
        timestamps = [value for value in base["event_ts"].to_pylist() if value is not None]
        assert all(value.microsecond % 1000 == 0 for value in timestamps)
        bad = pa.Table.from_batches(list(sources["e2e_edge_types_bad"].batches()))
        assert bad.num_rows == 100
        schema = pa.Table.from_batches(list(sources["e2e_edge_types_schema"].batches()))
        assert pa.types.is_string(schema.schema.field("amount").type)
        dup = pa.Table.from_batches(list(sources["e2e_edge_types_dup"].batches()))
        assert dup.num_rows == 101
        renamed = pa.Table.from_batches(list(sources["e2e_edge_types_renamed"].batches()))
        assert "full_name" in renamed.column_names
        assert "name" not in renamed.column_names
        filter_value = pa.scalar("2026-12-01", pa.string())
        base_filtered = base.filter(pc.equal(base["part"], filter_value))
        bad_filtered = bad.filter(pc.equal(bad["part"], filter_value))
        assert base_filtered.equals(bad_filtered)
    finally:
        dataset.close()
