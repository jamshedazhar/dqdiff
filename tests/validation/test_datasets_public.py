import pyarrow as pa
import pytest


def test_tpcds_uses_store_sales_schema_and_streams(tmp_path):
    import duckdb
    from e2e_lib.datasets import TpcdsDataset

    con = duckdb.connect()
    con.execute("CREATE TABLE store_sales (ss_sold_date_sk BIGINT, ss_ticket_number BIGINT, ss_item_sk BIGINT)")
    con.execute("INSERT INTO store_sales VALUES (1, 10, 100), (1, 10, 101)")
    dataset = TpcdsDataset(store_sales_sf=0.01, connection=con)
    try:
        sources = dataset.table_sources(include_volume=False)
        assert set(sources) == {"e2e_tpcds_store_sales"}
        assert sources["e2e_tpcds_store_sales"].rows == 2
        assert sum(batch.num_rows for batch in sources["e2e_tpcds_store_sales"].batches()) == 2
    finally:
        dataset.close()


@pytest.mark.live
def test_tpcds_generator_produces_28810_store_sales():
    from e2e_lib.datasets import TpcdsDataset

    dataset = TpcdsDataset(store_sales_sf=0.01)
    try:
        source = dataset.table_sources(include_volume=False)["e2e_tpcds_store_sales"]
        assert source.rows == 28_810
    finally:
        dataset.close()


def test_tlc_lowercases_columns_and_adds_trip_id(tmp_path):
    import pyarrow.parquet as pq
    from e2e_lib.datasets import TlcDataset

    path = tmp_path / "tlc.parquet"
    pq.write_table(
        pa.table(
            {
                "VendorID": [1, 2, 1],
                "PULocationID": [10, 20, 30],
                "Airport_fee": [0.0, 1.5, 0.0],
            }
        ),
        path,
    )
    dataset = TlcDataset(
        url="unused",
        cache_dir=tmp_path,
        light_rows=3,
        volume_rows=2,
        parquet_path=path,
    )
    try:
        sources = dataset.table_sources(include_volume=True)
        assert "e2e_tlc_trips" in sources
        assert "e2e_tlc_trips_bad" in sources
        assert "e2e_tlc_trips_volume" in sources
        base = pa.Table.from_batches(list(sources["e2e_tlc_trips"].batches()))
        assert base.column_names == ["trip_id", "vendorid", "pulocationid", "airport_fee"]
        assert base["trip_id"].to_pylist() == [0, 1, 2]
        assert sources["e2e_tlc_trips_volume"].rows == 2
        bad = pa.Table.from_batches(list(sources["e2e_tlc_trips_bad"].batches()))
        assert bad.num_rows == 3
    finally:
        dataset.close()


def test_tlc_truncates_timestamps_to_milliseconds(tmp_path):
    import datetime as dt

    import pyarrow.parquet as pq
    from e2e_lib.datasets import TlcDataset

    path = tmp_path / "tlc.parquet"
    pq.write_table(
        pa.table(
            {
                "VendorID": [1, 2, 1],
                "tpep_pickup_datetime": pa.array(
                    [dt.datetime(2026, 1, 1, 0, 0, 0, 123456)] * 3,
                    pa.timestamp("us"),
                ),
            }
        ),
        path,
    )
    dataset = TlcDataset(url="unused", cache_dir=tmp_path, light_rows=3, volume_rows=1, parquet_path=path)
    try:
        sources = dataset.table_sources(include_volume=True)
        base = pa.Table.from_batches(list(sources["e2e_tlc_trips"].batches()))
        volume = pa.Table.from_batches(list(sources["e2e_tlc_trips_volume"].batches()))
        assert base["tpep_pickup_datetime"][0].as_py().microsecond == 123000
        assert volume["tpep_pickup_datetime"][0].as_py().microsecond == 123000
    finally:
        dataset.close()


def test_tlc_where_filter_excludes_all_bad_rows(tmp_path):
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    from e2e_lib.datasets import TlcDataset

    path = tmp_path / "tlc.parquet"
    pq.write_table(
        pa.table(
            {
                "VendorID": [1, 2, 2, 1, 2, 2],
                "PULocationID": [10, 20, 30, 40, 50, 60],
                "Airport_fee": [0.0, 1.5, 2.5, 3.5, 4.5, 5.5],
            }
        ),
        path,
    )
    dataset = TlcDataset(url="unused", cache_dir=tmp_path, light_rows=6, volume_rows=2, parquet_path=path)
    try:
        sources = dataset.table_sources(include_volume=False)
        base = pa.Table.from_batches(list(sources["e2e_tlc_trips"].batches()))
        bad = pa.Table.from_batches(list(sources["e2e_tlc_trips_bad"].batches()))
        filter_value = pa.scalar(1, pa.int64())
        assert base.filter(pc.equal(base["vendorid"], filter_value)).equals(
            bad.filter(pc.equal(bad["vendorid"], filter_value))
        )
    finally:
        dataset.close()
