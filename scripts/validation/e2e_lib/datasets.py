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
        rows = int(connection.sql(f"SELECT count(*) FROM ({sql}) AS counted").fetchall()[0][0])
        schema = connection.sql(f"SELECT * FROM ({sql}) AS typed LIMIT 0").to_arrow_table().schema
        return TableSource(
            name=name,
            schema=schema,
            rows=rows,
            batches=lambda: iter(connection.sql(sql).to_arrow_reader(BATCH_SIZE)),
        )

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
