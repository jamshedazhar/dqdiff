def test_maxcompute_seeder_disables_local_timezone(monkeypatch):
    import sys
    import types

    from e2e_lib.config import MaxComputeConfig
    from e2e_lib.seed_maxcompute import MaxComputeSeeder

    fake_odps = types.ModuleType("odps")
    fake_odps.options = types.SimpleNamespace(local_timezone=True)
    fake_odps.ODPS = lambda **kwargs: object()
    monkeypatch.setitem(sys.modules, "odps", fake_odps)

    seeder = MaxComputeSeeder(
        MaxComputeConfig(project="p", endpoint="https://example"),
        {"access_key_id": "a", "access_key_secret": "b"},
        "r1",
    )

    assert seeder.client is not None
    assert fake_odps.options.local_timezone is False


def test_maxcompute_seeder_writes_batches_and_drops_tables(monkeypatch):
    import e2e_lib.seed_maxcompute as seed_maxcompute
    import pyarrow as pa

    def fail_stub():
        raise AssertionError("injected clients must not touch the PyODPS stub")

    monkeypatch.setattr(seed_maxcompute, "_stub_pandas_type_check", fail_stub)
    from e2e_lib.config import MaxComputeConfig
    from e2e_lib.datasets import TableSource
    from e2e_lib.seed_maxcompute import MaxComputeSeeder

    calls = []

    class FakeWriter:
        def __init__(self):
            self.rows = 0

        def write(self, batch):
            assert hasattr(batch, "num_rows")
            self.rows += batch.num_rows

        def close(self):
            calls.append(("close", self.rows))

    class FakeTable:
        def open_writer(self, arrow=False):
            calls.append(("arrow", arrow))
            return FakeWriter()

    class FakeReader:
        def __init__(self, rows):
            self.rows = rows

        def read_all(self):
            import pyarrow as pa

            return pa.table({"n": [self.rows]})

    class FakeInstance:
        def __init__(self, rows):
            self.rows = rows

        def wait_for_success(self):
            return self

        def open_reader(self, **kwargs):
            return FakeReader(self.rows)

    class FakeClient:
        def execute_sql(self, sql):
            calls.append(("sql", sql))
            rows = 1 if "preflight" in sql else 2
            return FakeInstance(rows)

        def get_table(self, name):
            return FakeTable()

        def delete_table(self, name):
            calls.append(("drop", name))

    source = TableSource(
        name="e2e_edge_types",
        schema=pa.schema([pa.field("id", pa.int64()), pa.field("amount", pa.decimal128(38, 9))]),
        rows=2,
        batches=lambda: iter(
            [
                pa.record_batch(
                    {"id": [1, 2], "amount": [None, None]},
                    schema=pa.schema([pa.field("id", pa.int64()), pa.field("amount", pa.decimal128(38, 9))]),
                )
            ]
        ),
    )
    seeder = MaxComputeSeeder(
        MaxComputeConfig(project="p", endpoint="https://example"),
        {"access_key_id": "a", "access_key_secret": "b"},
        "r1",
        client=FakeClient(),
    )
    seeder.preflight()
    seeder.preflight_types()
    stat = seeder.seed("e2e_edge_types", source)
    cleanup = seeder.cleanup()

    assert stat.rows == 2
    assert any("SELECT 1" in str(call[1]) for call in calls if call[0] == "sql")
    assert any("CREATE TABLE" in str(call[1]) for call in calls if call[0] == "sql")
    insert_sql = next(str(call[1]) for call in calls if call[0] == "sql" and "INSERT INTO" in str(call[1]))
    assert "CAST(1 AS TINYINT)" in insert_sql
    assert "CAST(1 AS SMALLINT)" in insert_sql
    assert ("arrow", True) in calls
    assert any(call[0] == "close" and call[1] == 2 for call in calls)
    assert any(call[0] == "drop" for call in calls)
    assert cleanup
