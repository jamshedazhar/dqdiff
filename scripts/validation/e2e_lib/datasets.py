from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import duckdb
import pyarrow as pa

BATCH_SIZE = 50_000


@dataclass(frozen=True)
class TableSource:
    name: str
    schema: pa.Schema
    rows: int
    batches: Callable[[], Iterator[pa.RecordBatch]]


class Dataset(Protocol):
    name: str

    def table_sources(self, include_volume: bool) -> dict[str, TableSource]: ...

    def close(self) -> None: ...


def _table_source(connection: duckdb.DuckDBPyConnection, name: str, sql: str) -> TableSource:
    rows = int(connection.sql(f"SELECT count(*) FROM ({sql}) AS counted").fetchall()[0][0])
    schema = connection.sql(f"SELECT * FROM ({sql}) AS typed LIMIT 0").to_arrow_table().schema
    return TableSource(
        name=name,
        schema=schema,
        rows=rows,
        batches=lambda: iter(connection.sql(sql).to_arrow_reader(BATCH_SIZE)),
    )


def _first_f_rows(table: pa.Table, count: int) -> list[int]:
    statuses = table["o_orderstatus"].to_pylist()
    return [index for index, status in enumerate(statuses) if status == "F"][:count]


def make_bad_orders(table: pa.Table) -> pa.Table:
    indices = _first_f_rows(table, 3)
    if len(indices) < 3:
        raise ValueError("TPC-H orders fixture needs at least three F rows")
    changed_index, removed_index, added_index = indices
    key_index = table.schema.get_field_index("o_orderkey")
    comment_index = table.schema.get_field_index("o_comment")
    max_key = max(table["o_orderkey"].to_pylist())

    comments = table["o_comment"].to_pylist()
    comments[changed_index] = "changed"
    changed = table.set_column(comment_index, "o_comment", pa.array(comments, type=table.schema.field(comment_index).type))
    kept = changed.filter(pa.array([index != removed_index for index in range(changed.num_rows)]))
    added = table.slice(added_index, 1)
    added = added.set_column(key_index, "o_orderkey", pa.array([max_key + 1], type=added.schema.field(key_index).type))
    added = added.set_column(comment_index, "o_comment", pa.array(["added"], type=added.schema.field(comment_index).type))
    return pa.concat_tables([kept, added])


class TpchDataset:
    name = "tpch"

    def __init__(self, orders_sf: float, volume_sf: float, temp_dir: Path | None = None) -> None:
        self._light = self._generate(orders_sf, temp_dir)
        self._volume = self._generate(volume_sf, temp_dir)

    @staticmethod
    def _generate(sf: float, temp_dir: Path | None) -> duckdb.DuckDBPyConnection:
        connection = duckdb.connect()
        try:
            if temp_dir is not None:
                temp_dir.mkdir(parents=True, exist_ok=True)
                connection.execute("SET temp_directory = ?", [str(temp_dir)])
            connection.execute("INSTALL tpch").fetchall()
            connection.execute("LOAD tpch").fetchall()
            connection.execute(f"CALL dbgen(sf={sf})").fetchall()
        except Exception:
            connection.close()
            raise
        return connection

    def _source(self, name: str, connection: duckdb.DuckDBPyConnection, sql: str) -> TableSource:
        return _table_source(connection, name, sql)

    def table_sources(self, include_volume: bool) -> dict[str, TableSource]:
        orders_sql = "SELECT * FROM orders"
        sources = {
            "e2e_tpch_orders": self._source("e2e_tpch_orders", self._light, orders_sql),
        }
        orders = self._light.sql(orders_sql).to_arrow_table()
        bad = make_bad_orders(orders)
        sources["e2e_tpch_orders_bad"] = TableSource(
            name="e2e_tpch_orders_bad",
            schema=bad.schema,
            rows=bad.num_rows,
            batches=lambda: iter(bad.to_batches(max_chunksize=BATCH_SIZE)),
        )
        if include_volume:
            sources["e2e_tpch_lineitem"] = self._source(
                "e2e_tpch_lineitem",
                self._volume,
                "SELECT * FROM lineitem",
            )
        return sources

    def close(self) -> None:
        for connection in (self._light, self._volume):
            try:
                connection.close()
            except Exception:
                pass


class TpcdsDataset:
    name = "tpcds"

    def __init__(self, store_sales_sf: float, connection: duckdb.DuckDBPyConnection | None = None) -> None:
        self._owns_connection = connection is None
        self._connection = connection or duckdb.connect()
        if self._owns_connection:
            try:
                self._connection.execute("INSTALL tpcds").fetchall()
                self._connection.execute("LOAD tpcds").fetchall()
                self._connection.execute(f"CALL dsdgen(sf={store_sales_sf})").fetchall()
            except Exception:
                self._connection.close()
                raise

    def table_sources(self, include_volume: bool) -> dict[str, TableSource]:
        del include_volume
        return {
            "e2e_tpcds_store_sales": _table_source(
                self._connection,
                "e2e_tpcds_store_sales",
                "SELECT * FROM store_sales",
            )
        }

    def close(self) -> None:
        if self._owns_connection:
            self._connection.close()


TLC_SIZE = 49_961_641


def lower_tlc_columns(table: pa.Table) -> pa.Table:
    return table.rename_columns([name.lower() for name in table.column_names])


def _with_trip_id(table: pa.Table, start: int) -> pa.Table:
    ids = pa.array(range(start, start + table.num_rows), type=pa.int64())
    return table.add_column(0, "trip_id", ids)


def _change_first_value(table: pa.Table, column_index: int) -> pa.Table:
    column = table.column(column_index)
    field = table.schema.field(column_index)
    value = column[0].as_py()
    if pa.types.is_integer(field.type):
        replacement = (value or 0) + 1
    elif pa.types.is_floating(field.type):
        replacement = (value or 0.0) + 1.0
    elif pa.types.is_string(field.type):
        replacement = f"{value or ''}-changed"
    elif pa.types.is_timestamp(field.type):
        replacement = value.replace(microsecond=(value.microsecond + 1) % 1_000_000) if value else value
    else:
        replacement = value
    values = column.to_pylist()
    values[0] = replacement
    return table.set_column(column_index, field.name, pa.array(values, type=field.type))


class TlcDataset:
    name = "tlc"

    def __init__(
        self,
        url: str,
        cache_dir: Path,
        light_rows: int,
        volume_rows: int,
        parquet_path: Path | None = None,
    ) -> None:
        self.url = url
        self.cache_dir = cache_dir
        self.light_rows = light_rows
        self.volume_rows = volume_rows
        self.parquet_path = parquet_path or self._ensure_parquet()
        self._file = None

    def _ensure_parquet(self) -> Path:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        target = self.cache_dir / "yellow_tripdata_2024-01.parquet"
        if target.exists() and target.stat().st_size == TLC_SIZE:
            return target
        temporary = target.with_suffix(".part")
        import urllib.request

        urllib.request.urlretrieve(self.url, temporary)
        if self.url.startswith("https://d37ci6vzurychx.cloudfront.net/") and temporary.stat().st_size != TLC_SIZE:
            temporary.unlink(missing_ok=True)
            raise ValueError(f"TLC download size mismatch: {temporary.stat().st_size} != {TLC_SIZE}")
        temporary.replace(target)
        return target

    @property
    def file(self):
        if self._file is None:
            import pyarrow.parquet as pq

            self._file = pq.ParquetFile(self.parquet_path)
        return self._file

    def _read_table(self, limit: int, start: int = 0) -> pa.Table:
        batches = []
        remaining = limit
        for batch in self.file.iter_batches(batch_size=min(BATCH_SIZE, max(limit, 1))):
            if remaining <= 0:
                break
            if batch.num_rows > remaining:
                batch = batch.slice(0, remaining)
            batches.append(batch)
            remaining -= batch.num_rows
        if not batches:
            import pyarrow as pa

            return pa.table({})
        import pyarrow as pa

        return _with_trip_id(lower_tlc_columns(pa.Table.from_batches(batches)), start)

    def _volume_batches(self) -> Iterator[pa.RecordBatch]:
        remaining = min(self.volume_rows, self.file.metadata.num_rows)
        offset = 0
        for batch in self.file.iter_batches(batch_size=BATCH_SIZE):
            if remaining <= 0:
                return
            if batch.num_rows > remaining:
                batch = batch.slice(0, remaining)
            table = _with_trip_id(lower_tlc_columns(pa.Table.from_batches([batch])), offset)
            yield from table.to_batches()
            offset += table.num_rows
            remaining -= table.num_rows

    def table_sources(self, include_volume: bool) -> dict[str, TableSource]:
        base = self._read_table(self.light_rows)
        sources = {
            "e2e_tlc_trips": TableSource(
                name="e2e_tlc_trips",
                schema=base.schema,
                rows=base.num_rows,
                batches=lambda: iter(base.to_batches(max_chunksize=BATCH_SIZE)),
            )
        }
        bad = _change_first_value(base, 1)
        kept = bad.filter(pa.array([index != 1 for index in range(bad.num_rows)]))
        added = base.slice(2, 1)
        id_field = added.schema.field(0)
        added = added.set_column(0, id_field.name, pa.array([base.num_rows], type=id_field.type))
        bad = pa.concat_tables([kept, added])
        sources["e2e_tlc_trips_bad"] = TableSource(
            name="e2e_tlc_trips_bad",
            schema=bad.schema,
            rows=bad.num_rows,
            batches=lambda: iter(bad.to_batches(max_chunksize=BATCH_SIZE)),
        )
        if include_volume:
            rows = min(self.volume_rows, self.file.metadata.num_rows)
            sources["e2e_tlc_trips_volume"] = TableSource(
                name="e2e_tlc_trips_volume",
                schema=base.schema,
                rows=rows,
                batches=self._volume_batches,
            )
        return sources

    def close(self) -> None:
        self._file = None
