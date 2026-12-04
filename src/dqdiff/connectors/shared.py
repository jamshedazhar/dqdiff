import datetime as dt
from collections.abc import Callable, Iterator, Sequence
from typing import Any

import pyarrow as pa

from dqdiff.errors import ConnectorNotInstalledError


def load_extension(connection: Any, name: str) -> None:
    try:
        connection.execute(f"LOAD {name}")  # type: ignore[attr-defined]
    except Exception as exc:
        raise ConnectorNotInstalledError(
            f'DuckDB extension "{name}" is not available. Run "INSTALL {name};" in DuckDB, then retry.'
        ) from exc


def sql_value(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, dt.datetime):
        return "'" + value.isoformat(sep=" ") + "'"
    if isinstance(value, (dt.date, dt.time)):
        return "'" + value.isoformat() + "'"
    return "'" + str(value).replace("'", "''") + "'"


def batched_in_scan(
    execute: Callable[[str], pa.RecordBatchReader],
    table_sql: str,
    key_columns: Sequence[str],
    keys: pa.Table,
    columns: Sequence[str],
    quote: Callable[[str], str],
    batch_size: int = 1_000,
    literal: Callable[[object], str] = sql_value,
    row_value_in: bool = True,
) -> pa.RecordBatchReader:
    projection = ", ".join(quote(column) for column in columns) or "*"
    key_sql = ", ".join(quote(column) for column in key_columns)
    if keys.num_rows == 0:
        return execute(f"SELECT {projection} FROM {table_sql} WHERE 1 = 0")
    sqls = []
    for offset in range(0, keys.num_rows, batch_size):
        rows = keys.slice(offset, batch_size).to_pylist()
        present = [row for row in rows if all(row[column] is not None for column in key_columns)]
        missing = [row for row in rows if any(row[column] is None for column in key_columns)]
        if present:
            if row_value_in or len(key_columns) == 1:
                values = ", ".join(
                    "(" + ", ".join(literal(row[column]) for column in key_columns) + ")" for row in present
                )
                sqls.append(f"SELECT {projection} FROM {table_sql} WHERE ({key_sql}) IN ({values})")
            else:
                alternatives = []
                for row in present:
                    terms = " AND ".join(f"{quote(column)} = {literal(row[column])}" for column in key_columns)
                    alternatives.append(f"({terms})")
                sqls.append(f"SELECT {projection} FROM {table_sql} WHERE " + " OR ".join(alternatives))
        if missing:
            alternatives = []
            for row in missing:
                terms = " AND ".join(
                    f"{quote(column)} IS NULL" if row[column] is None else f"{quote(column)} = {literal(row[column])}"
                    for column in key_columns
                )
                alternatives.append(f"({terms})")
            sqls.append(f"SELECT {projection} FROM {table_sql} WHERE " + " OR ".join(alternatives))
    first = execute(sqls[0])

    def batches() -> Iterator[pa.RecordBatch]:
        yield from first
        for sql in sqls[1:]:
            yield from execute(sql)

    return pa.RecordBatchReader.from_batches(first.schema, batches())
