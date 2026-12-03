import pyarrow as pa


class FakeDuckDBResult:
    def __init__(self, table: pa.Table) -> None:
        self.table = table

    def to_arrow_table(self) -> pa.Table:
        return self.table

    def to_arrow_reader(self, batch_size: int = 1_000_000) -> pa.RecordBatchReader:
        return self.table.to_reader(max_chunksize=batch_size)


class FakeDuckDBConnection:
    def __init__(self, table: pa.Table | None = None) -> None:
        self.table = table or pa.table({"id": [1]})
        self.queries: list[str] = []

    def sql(self, sql: str) -> FakeDuckDBResult:
        self.queries.append(sql)
        return FakeDuckDBResult(self.table)
