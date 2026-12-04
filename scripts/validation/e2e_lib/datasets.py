import contextlib
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.compute as pc

BATCH_SIZE = 50_000


@dataclass(frozen=True)
class TableSource:
    name: str
    schema: pa.Schema
    rows: int
    batches: Callable[[], Iterator[pa.RecordBatch]]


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
    changed = table.set_column(
        comment_index, "o_comment", pa.array(comments, type=table.schema.field(comment_index).type)
    )
    kept = changed.filter(pa.array([index != removed_index for index in range(changed.num_rows)]))
    added = table.slice(added_index, 1)
    added = added.set_column(key_index, "o_orderkey", pa.array([max_key + 1], type=added.schema.field(key_index).type))
    added = added.set_column(
        comment_index, "o_comment", pa.array(["added"], type=added.schema.field(comment_index).type)
    )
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
            with contextlib.suppress(Exception):
                connection.close()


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


def _truncate_timestamps(table: pa.Table) -> pa.Table:
    for index, field in enumerate(table.schema):
        if pa.types.is_timestamp(field.type):
            table = table.set_column(index, field.name, pc.floor_temporal(table.column(index), unit="millisecond"))
    return table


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
            return pa.table({})
        return _truncate_timestamps(_with_trip_id(lower_tlc_columns(pa.Table.from_batches(batches)), start))

    def _volume_batches(self) -> Iterator[pa.RecordBatch]:
        remaining = min(self.volume_rows, self.file.metadata.num_rows)
        offset = 0
        for batch in self.file.iter_batches(batch_size=BATCH_SIZE):
            if remaining <= 0:
                return
            if batch.num_rows > remaining:
                batch = batch.slice(0, remaining)
            table = _truncate_timestamps(_with_trip_id(lower_tlc_columns(pa.Table.from_batches([batch])), offset))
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
        vendor_index = base.schema.get_field_index("vendorid") if "vendorid" in base.column_names else 1
        candidates = [index for index, value in enumerate(base["vendorid"].to_pylist()) if value == 2][:3]
        if len(candidates) < 3:
            candidates = list(range(min(3, base.num_rows)))
        changed_index, removed_index, added_index = candidates
        fee_index = base.schema.get_field_index("airport_fee") if "airport_fee" in base.column_names else 1
        fee_field = base.schema.field(fee_index)
        fees = base.column(fee_index).to_pylist()
        value = fees[changed_index]
        if pa.types.is_timestamp(fee_field.type):
            fees[changed_index] = (value or datetime(2026, 1, 1)) + timedelta(milliseconds=1)
        elif pa.types.is_integer(fee_field.type) or pa.types.is_floating(fee_field.type):
            fees[changed_index] = (value or 0) + 1
        elif pa.types.is_string(fee_field.type):
            fees[changed_index] = f"{value or ''}-changed"
        changed = base.set_column(fee_index, fee_field.name, pa.array(fees, type=fee_field.type))
        kept = changed.filter(pa.array([index != removed_index for index in range(changed.num_rows)]))
        added = base.slice(added_index, 1)
        id_field = added.schema.field(0)
        added = added.set_column(0, id_field.name, pa.array([base.num_rows], type=id_field.type))
        vendor_field = added.schema.field(vendor_index)
        added = added.set_column(
            vendor_index,
            vendor_field.name,
            pa.array([2], type=vendor_field.type),
        )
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


EDGE_COLUMNS = [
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
    "nullable_int",
    "nullable_decimal",
    "nullable_text",
    "code",
    "score",
    "count_col",
]


def _edge_table(rows: int) -> pa.Table:
    ids = list(range(rows))
    names = ["héllo-世界", "O'Brien", 'quote"inside', "", None]
    payloads = [b"\x00\xff", b"", None]
    dates = [date(1970, 1, 1), date(2024, 2, 29), date(1969, 12, 31), None]
    timestamps = [
        datetime(2026, 12, 1, 1, 2, 3, 123000),
        datetime(1969, 12, 31, 23, 59, 59, 999000),
        datetime(2038, 1, 19, 3, 14, 7),
        None,
    ]
    ratios = [0.0, -0.0, 1e20, 1.23456789012345]
    amounts = []
    for value in ids:
        amount = Decimal(value) / Decimal(1000)
        amounts.append(-amount if value % 2 else amount)
    nullable_decimals = [None if value % 5 == 0 else Decimal(value) / Decimal(100) for value in ids]
    return pa.Table.from_arrays(
        [
            pa.array(ids, pa.int64()),
            pa.array(["2026-12-01" if value % 2 == 0 else "2026-12-02" for value in ids], pa.string()),
            pa.array([value % 3 == 0 for value in ids], pa.bool_()),
            pa.array([value * 17 - 50_000 for value in ids], pa.int32()),
            pa.array([value * 1_000_000_007 for value in ids], pa.int64()),
            pa.array(amounts, pa.decimal128(38, 9)),
            pa.array([ratios[value % len(ratios)] for value in ids], pa.float64()),
            pa.array([names[value % len(names)] for value in ids], pa.string()),
            pa.array([f"note-{value % 10}-" + ("x" * 100) for value in ids], pa.string()),
            pa.array([payloads[value % len(payloads)] for value in ids], pa.binary()),
            pa.array([dates[value % len(dates)] for value in ids], pa.date32()),
            pa.array([timestamps[value % len(timestamps)] for value in ids], pa.timestamp("us")),
            pa.array([None if value % 7 == 0 else value for value in ids], pa.int32()),
            pa.array(nullable_decimals, pa.decimal128(18, 4)),
            pa.array([None if value % 6 == 0 else f"text-{value}" for value in ids], pa.string()),
            pa.array([None if value % 11 == 0 else chr(65 + value % 3) for value in ids], pa.string()),
            pa.array([[0.5, -1.5, 2.25, 1e20][value % 4] for value in ids], pa.float64()),
            pa.array([value * 3 for value in ids], pa.int64()),
        ],
        names=EDGE_COLUMNS,
    )


class EdgeDataset:
    name = "edge"

    def __init__(self, light_rows: int) -> None:
        self.light_rows = light_rows
        self._base = _edge_table(light_rows)

    def _sources(self) -> dict[str, TableSource]:
        base = self._base
        part_index = base.schema.get_field_index("part")
        id_index = base.schema.get_field_index("id")
        notes_index = base.schema.get_field_index("notes")
        candidates = [index for index, value in enumerate(base["part"].to_pylist()) if value == "2026-12-02"][:3]
        if len(candidates) < 3:
            raise ValueError("edge fixture needs at least three 2026-12-02 rows")
        changed_index, removed_index, added_index = candidates
        notes = base["notes"].to_pylist()
        notes[changed_index] = notes[changed_index] + "-changed"
        changed = base.set_column(notes_index, "notes", pa.array(notes, pa.string()))
        removed = changed.filter(pa.array([index != removed_index for index in range(changed.num_rows)]))
        added = base.slice(added_index, 1)
        added = added.set_column(id_index, "id", pa.array([base.num_rows], pa.int64()))
        added = added.set_column(part_index, "part", pa.array(["2026-12-02"], pa.string()))
        bad = pa.concat_tables([removed, added])

        amount_index = base.schema.get_field_index("amount")
        amount_text = [str(value) if value is not None else None for value in base["amount"].to_pylist()]
        schema_variant = base.set_column(amount_index, "amount", pa.array(amount_text, pa.string()))

        duplicate = pa.concat_tables([base, base.slice(0, 1)])
        renamed = base.rename_columns(["full_name" if name == "name" else name for name in base.column_names])

        def source(name: str, table: pa.Table) -> TableSource:
            return TableSource(
                name=name,
                schema=table.schema,
                rows=table.num_rows,
                batches=lambda: iter(table.to_batches(max_chunksize=BATCH_SIZE)),
            )

        return {
            "e2e_edge_types": source("e2e_edge_types", base),
            "e2e_edge_types_bad": source("e2e_edge_types_bad", bad),
            "e2e_edge_types_schema": source("e2e_edge_types_schema", schema_variant),
            "e2e_edge_types_dup": source("e2e_edge_types_dup", duplicate),
            "e2e_edge_types_renamed": source("e2e_edge_types_renamed", renamed),
        }

    def table_sources(self, include_volume: bool) -> dict[str, TableSource]:
        del include_volume
        return self._sources()

    def close(self) -> None:
        self._base = self._base.slice(0, 0)
