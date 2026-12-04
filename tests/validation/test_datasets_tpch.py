import pyarrow as pa


def test_tpch_orders_light_and_bad_variants():
    from e2e_lib.datasets import TpchDataset

    dataset = TpchDataset(orders_sf=0.001, volume_sf=0.001)
    try:
        sources = dataset.table_sources(include_volume=False)
        assert set(sources) == {"e2e_tpch_orders", "e2e_tpch_orders_bad"}
        assert sources["e2e_tpch_orders"].rows == 1500
        assert sources["e2e_tpch_orders_bad"].rows == 1500
        bad = pa.Table.from_batches(list(sources["e2e_tpch_orders_bad"].batches()))
        base = pa.Table.from_batches(list(sources["e2e_tpch_orders"].batches()))
        assert bad.num_rows == base.num_rows
        assert "changed" in bad["o_comment"].to_pylist()
        assert "added" in bad["o_comment"].to_pylist()
        base_keys = set(base["o_orderkey"].to_pylist())
        bad_keys = set(bad["o_orderkey"].to_pylist())
        assert len(bad_keys - base_keys) == 1
        assert len(base_keys - bad_keys) == 1
    finally:
        dataset.close()


def test_tpch_volume_is_streamed_and_composite_key_ready():
    from e2e_lib.datasets import TpchDataset

    dataset = TpchDataset(orders_sf=0.001, volume_sf=0.001)
    try:
        sources = dataset.table_sources(include_volume=True)
        assert "e2e_tpch_lineitem" in sources
        assert sources["e2e_tpch_lineitem"].rows == 6005
        batches = list(sources["e2e_tpch_lineitem"].batches())
        assert sum(batch.num_rows for batch in batches) == 6005
        assert batches[0].num_rows <= 50_000
    finally:
        dataset.close()
