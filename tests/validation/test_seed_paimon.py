def test_paimon_seeder_roundtrip_on_filesystem_catalog(tmp_path):
    import pyarrow as pa
    from e2e_lib.config import DlfConfig
    from e2e_lib.datasets import TableSource
    from e2e_lib.seed_paimon import PaimonSeeder

    dataset = TableSource(
        name="e2e_edge_types",
        schema=pa.schema([pa.field("id", pa.int64()), pa.field("name", pa.string())]),
        rows=2,
        batches=lambda: iter(
            [
                pa.record_batch({"id": [1, 2], "name": ["a", "b"]}),
            ]
        ),
    )
    seeder = PaimonSeeder(
        DlfConfig(region="local", catalog="local", endpoint="", oss_endpoint=""),
        {},
        "r1",
        catalog_options={"metastore": "filesystem", "warehouse": str(tmp_path)},
    )
    try:
        seeder.preflight()
        seeder.prepare()
        stat = seeder.seed("e2e_edge_types", dataset)
        assert stat.rows == 2
        assert stat.status == "ok"
    finally:
        cleanup = seeder.cleanup()
    assert any(item.resource.endswith("_paimon") and item.status == "ok" for item in cleanup)
