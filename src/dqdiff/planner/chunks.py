import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from math import ceil

from dqdiff.config.models import SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition
from dqdiff.dialects.base import Dialect
from dqdiff.errors import ChunkPlanningError
from dqdiff.schema.normalize import physical_name

MAX_DISTINCT_VALUES = 100
MAX_CHUNKS = 10_000
INTEGER_TYPES = (
    "TINYINT",
    "SMALLINT",
    "INTEGER",
    "BIGINT",
    "HUGEINT",
    "UTINYINT",
    "USMALLINT",
    "UINTEGER",
    "UBIGINT",
    "UHUGEINT",
    "INT64",
    "INT32",
    "INT16",
    "INT8",
)
Ref = tuple[Connector, SourceRef, Sequence[ColumnInfo] | None, Dialect | None]


@dataclass(frozen=True)
class Predicate:
    column: str
    op: str
    value: str | None = None


@dataclass(frozen=True)
class Chunk:
    id: str
    predicates: tuple[Predicate, ...]
    estimated_rows: int | None = None


def quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def relation_sql(
    ref: SourceRef,
    dialect: Dialect | None = None,
    catalog: str | None = None,
) -> str:
    if ref.query is not None:
        alias = dialect.query_alias() if dialect else "AS __dqdiff_relation"
        return f"({ref.query}) {alias}"
    if ref.table is None:
        raise ChunkPlanningError("table or query is required")
    quote_fn = dialect.quote if dialect else quote
    parts = ([catalog] if catalog else []) + ([ref.database] if ref.database else []) + [ref.table]
    names = [dialect.table_identifier(part) for part in parts] if dialect else parts
    return ".".join(quote_fn(part) for part in names)


def filtered_relation_sql(
    ref: SourceRef,
    dialect: Dialect | None = None,
    catalog: str | None = None,
) -> str:
    relation = relation_sql(ref, dialect, catalog)
    return f"{relation} WHERE ({ref.where})" if ref.where else relation


def fetch(connector: Connector, sql: str) -> list[dict]:
    return connector.execute_arrow(sql).read_all().to_pylist()


def min_max(refs: list[Ref], column: str) -> tuple[str, str] | None:
    values = []
    for connector, ref, columns, dialect in refs:
        physical = physical_name(columns, column)
        quote_fn = dialect.quote if dialect else quote
        sql = (
            f"SELECT min({quote_fn(physical)}) AS {quote_fn('lo')}, "
            f"max({quote_fn(physical)}) AS {quote_fn('hi')} "
            f"FROM {filtered_relation_sql(ref, dialect, connector.catalog_prefix)}"
        )
        row = fetch(connector, sql)[0]
        if row["lo"] is not None and row["hi"] is not None:
            values.append((row["lo"], row["hi"]))
    if not values:
        return None
    return str(min(value[0] for value in values)), str(max(value[1] for value in values))


def distinct_values(refs: list[Ref], column: str) -> list[str]:
    values = set()
    for connector, ref, columns, dialect in refs:
        physical = physical_name(columns, column)
        quote_fn = dialect.quote if dialect else quote
        base = (
            f"SELECT DISTINCT {quote_fn(physical)} AS {quote_fn('value')} "
            f"FROM {filtered_relation_sql(ref, dialect, connector.catalog_prefix)} "
            f"WHERE {quote_fn(physical)} IS NOT NULL ORDER BY {quote_fn('value')}"
        )
        sql = (
            dialect.limit_sql(base, MAX_DISTINCT_VALUES + 1)
            if dialect is not None
            else f"SELECT * FROM ({base}) AS __dqdiff_limit LIMIT {MAX_DISTINCT_VALUES + 1}"
        )
        rows = fetch(connector, sql)
        values.update(str(row["value"]) for row in rows)
    return sorted(values)


def chunk(prefix: tuple[Predicate, ...]) -> Chunk:
    identity = repr(tuple((item.column, item.op, item.value) for item in prefix))
    return Chunk(hashlib.md5(identity.encode()).hexdigest()[:16], prefix)


def column_type(refs: list[Ref], column: str) -> str | None:
    for _, _, columns, _ in refs:
        for candidate in columns or ():
            if candidate.name == column:
                return candidate.type_name.upper()
    return None


def range_chunks(
    refs: list[Ref],
    column: str,
    max_rows: int,
    prefix: tuple[Predicate, ...],
) -> list[Chunk]:
    bounds = min_max(refs, column)
    if bounds is None:
        return []
    low, high = bounds
    type_name = column_type(refs, column) or ""
    if not type_name.startswith(INTEGER_TYPES):
        values = distinct_values(refs, column)
        if not values or len(values) > MAX_DISTINCT_VALUES:
            raise ChunkPlanningError(
                f"cannot split column {column!r} of type {type_name or 'unknown'}; "
                "provide chunk_by or a narrower where"
            )
        return [chunk(prefix + (Predicate(column, "=", value),)) for value in values]
    try:
        low_number, high_number = int(low), int(high)
    except ValueError:
        values = distinct_values(refs, column)
        if not values or len(values) > MAX_DISTINCT_VALUES:
            raise ChunkPlanningError(
                f"cannot range-split column {column!r} with non-integer bounds"
            ) from None
        return [chunk(prefix + (Predicate(column, "=", value),)) for value in values]

    if low_number == high_number:
        return [chunk(prefix + (Predicate(column, "=", str(low_number)),))]
    count = ceil((high_number - low_number + 1) / max_rows)
    if count > MAX_CHUNKS:
        values = distinct_values(refs, column)
        if 0 < len(values) <= MAX_DISTINCT_VALUES:
            return [chunk(prefix + (Predicate(column, "=", value),)) for value in values]
        raise ChunkPlanningError(
            f"column {column!r} would require {count} chunks; provide chunk_by or a narrower where"
        )
    result = []
    for index in range(count):
        start = low_number + index * max_rows
        end = min(start + max_rows - 1, high_number)
        result.append(
            chunk(
                prefix
                + (
                    Predicate(column, ">=", str(start)),
                    Predicate(column, "<=", str(end)),
                )
            )
        )
    return result


def plan_key_columns(
    refs: list[Ref],
    columns: list[str],
    max_rows: int,
    prefix: tuple[Predicate, ...] = (),
) -> list[Chunk]:
    if not columns:
        return [chunk(prefix)]
    first, rest = columns[0], columns[1:]
    if rest:
        values = distinct_values(refs, first)
        if 0 < len(values) <= MAX_DISTINCT_VALUES:
            chunks = []
            for value in values:
                chunks.extend(
                    plan_key_columns(
                        refs,
                        rest,
                        max_rows,
                        prefix + (Predicate(first, "=", value),),
                    )
                )
            return chunks
    return range_chunks(refs, first, max_rows, prefix)


def partition_predicates(partition: Partition) -> tuple[Predicate, ...]:
    return tuple(
        Predicate(column, "=", value) for column, value in sorted(partition.values.items())
    )


def non_null_guard(columns: Sequence[str]) -> tuple[Predicate, ...]:
    return tuple(Predicate(column, "IS NOT NULL") for column in columns)


def bounded_count(
    connector: Connector,
    ref: SourceRef,
    dialect: Dialect | None,
    limit: int,
) -> int:
    relation = filtered_relation_sql(ref, dialect, connector.catalog_prefix)
    base = f"SELECT 1 FROM {relation}"
    limited = (
        dialect.limit_sql(base, limit)
        if dialect is not None
        else f"SELECT * FROM ({base}) AS __dqdiff_limit LIMIT {limit}"
    )
    row = fetch(connector, f"SELECT count(*) AS n FROM ({limited}) AS counted")[0]
    return int(row["n"])


def column_nullable(refs: list[Ref], column: str) -> bool:
    found = False
    for _, _, columns, _ in refs:
        for candidate in columns or ():
            if candidate.name == column:
                found = True
                if candidate.nullable:
                    return True
    return not found


def null_pattern_chunks(refs: list[Ref], columns: Sequence[str]) -> list[Chunk]:
    chunks = []
    for index, column in enumerate(columns):
        if not column_nullable(refs, column):
            continue
        prefix = tuple(Predicate(previous, "IS NOT NULL") for previous in columns[:index])
        chunks.append(chunk(prefix + (Predicate(column, "IS NULL"),)))
    return chunks


def plan_chunks(
    source: SourceRef,
    source_connector: Connector,
    destination: SourceRef,
    destination_connector: Connector,
    key: list[str] | None,
    chunk_by: str | None,
    max_rows: int,
    source_columns: Sequence[ColumnInfo] | None = None,
    destination_columns: Sequence[ColumnInfo] | None = None,
    source_dialect: Dialect | None = None,
    destination_dialect: Dialect | None = None,
    single_chunk: bool = False,
) -> list[Chunk]:
    if single_chunk:
        return [chunk(())]
    refs = [
        (source_connector, source, source_columns, source_dialect),
        (destination_connector, destination, destination_columns, destination_dialect),
    ]
    partitions = {
        partition_predicates(partition): partition
        for connector, ref, _, _ in refs
        for partition in connector.list_partitions(ref)
    }
    columns = list(dict.fromkeys(([chunk_by] if chunk_by else []) + (key or [])))
    for column in columns:
        type_name = column_type(refs, column) or ""
        if type_name.startswith(("BLOB", "BINARY", "VARBINARY")):
            raise ChunkPlanningError(
                f"cannot chunk binary column {column!r}; use single_chunk or a text key"
            )
    if partitions:
        chunks = []
        for predicates in partitions:
            if key:
                planned = plan_key_columns(refs, columns, max_rows, prefix=predicates)
            else:
                planned = [chunk(predicates)]
            chunks.extend(
                chunk(candidate.predicates + non_null_guard(columns)) for candidate in planned
            )
            partition_columns = {predicate.column for predicate in predicates}
            null_columns = [column for column in columns if column not in partition_columns]
            for null_chunk in null_pattern_chunks(refs, null_columns):
                chunks.append(chunk(predicates + null_chunk.predicates))
        partition_names = sorted(
            {predicate.column for predicates in partitions for predicate in predicates}
        )
        chunks.extend(null_pattern_chunks(refs, partition_names))
        return chunks

    if columns:
        chunks = [
            chunk(candidate.predicates + non_null_guard(columns))
            for candidate in plan_key_columns(refs, columns, max_rows)
        ]
        chunks.extend(null_pattern_chunks(refs, columns))
        return chunks

    estimates = [
        estimate
        for connector, ref, _, _ in refs
        if (estimate := connector.estimate_rows(ref)) is not None
    ]
    if not estimates:
        estimates = [
            bounded_count(connector, ref, dialect, max_rows + 1)
            for connector, ref, _, dialect in refs
        ]
    if max(estimates) <= max_rows:
        return [chunk(())]
    raise ChunkPlanningError("table is too large for a single chunk; provide a key or chunk_by")
