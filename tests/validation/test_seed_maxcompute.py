def test_maxcompute_record_preserves_typed_values():
    import datetime as dt
    from decimal import Decimal

    from e2e_lib.seed_maxcompute import maxcompute_record

    moment = dt.datetime(2026, 12, 1, 1, 2, 3, 123456)
    amount = Decimal("1.234567890")
    assert maxcompute_record(moment) == moment
    assert maxcompute_record(amount) == amount
    assert maxcompute_record(b"\x00\xff") == b"\x00\xff"


def test_maxcompute_seeder_writes_batches_and_drops_tables():
    import pyarrow as pa
    from e2e_lib.config import MaxComputeConfig
    from e2e_lib.datasets import TableSource
    from e2e_lib.seed_maxcompute import MaxComputeSeeder

    calls = []

    class FakeWriter:
        def __init__(self):
            self.rows = 0

        def write(self, records):
            self.rows += len(records)

        def close(self):
            calls.append(("close", self.rows))

    class FakeTable:
        def open_writer(self):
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
    assert any(call[0] == "close" and call[1] == 2 for call in calls)
    assert any(call[0] == "drop" for call in calls)
    assert cleanup
