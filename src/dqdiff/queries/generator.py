import datetime as dt
from collections.abc import Sequence

from dqdiff.config.models import SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.dialects.base import Dialect
from dqdiff.errors import MappingValidationError
from dqdiff.planner.chunks import Chunk, Predicate
from dqdiff.schema.normalize import physical_name


def sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class QueryGenerator:
    def relation_sql(self, ref: SourceRef, dialect: Dialect, catalog: str | None = None) -> str:
        if ref.query is not None:
            return f"({ref.query}) {dialect.query_alias()}"
        if ref.table is None:
            raise MappingValidationError("table or query is required")
        parts = (
            ([catalog] if catalog else []) + ([ref.database] if ref.database else []) + [ref.table]
        )
        return ".".join(dialect.quote(dialect.table_identifier(part)) for part in parts)

    def predicate_sql(
        self,
        predicate: Predicate,
        dialect: Dialect,
        columns: Sequence[ColumnInfo] | None = None,
    ) -> str:
        column = dialect.quote(physical_name(columns, predicate.column))
        if predicate.op in {"IS NULL", "IS NOT NULL"}:
            return f"{column} {predicate.op}"
        if predicate.value is None:
            raise MappingValidationError(f"predicate {predicate.column!r} has no value")
        value: object = predicate.value
        if columns:
            column_info = next(
                (
                    item
                    for item in columns
                    if item.name == predicate.column or item.physical == predicate.column
                ),
                None,
            )
            if column_info is not None:
                type_name = column_info.type_name.upper()
                try:
                    if type_name == "DATE":
                        value = dt.date.fromisoformat(str(value)[:10])
                    elif type_name.startswith("TIMESTAMP"):
                        value = dt.datetime.fromisoformat(str(value))
                except ValueError:
                    pass
        return f"{column} {predicate.op} {dialect.literal(value)}"

    def where_sql(
        self,
        ref: SourceRef,
        chunk: Chunk | None,
        dialect: Dialect,
        columns: Sequence[ColumnInfo] | None = None,
    ) -> str:
        clauses = []
        if ref.where:
            clauses.append(f"({ref.where})")
        if chunk:
            clauses.extend(
                self.predicate_sql(predicate, dialect, columns) for predicate in chunk.predicates
            )
        return " AND ".join(clauses)

    def fingerprint_sql(
        self,
        ref: SourceRef,
        dialect: Dialect,
        columns: Sequence[ColumnInfo],
        key: Sequence[str] | None,
        chunk: Chunk | None,
        algorithm: str,
        catalog: str | None = None,
    ) -> str:
        by_name = {column.name: column for column in columns}
        key_columns = []
        if key:
            try:
                key_columns = [by_name[name] for name in key]
            except KeyError as exc:
                raise MappingValidationError(f"key column is not in the schema: {exc}") from exc

        hash_sql = dialect.row_hash(columns, key, algorithm)
        key_alias = dialect.quote("__key")
        hash_alias = dialect.quote("__hash")
        if key_columns:
            raw_keys = ", ".join(
                f"{dialect.quote(column.physical)} AS {dialect.quote(column.name)}"
                for column in key_columns
            )
            select = (
                f"{dialect.key_expr(key_columns)} AS {key_alias}, "
                f"{hash_sql} AS {hash_alias}, {raw_keys}"
            )
        else:
            select = f"{hash_sql} AS {hash_alias}"

        sql = f"SELECT {select} FROM {self.relation_sql(ref, dialect, catalog)}"
        where = self.where_sql(ref, chunk, dialect, columns)
        return f"{sql} WHERE {where}" if where else sql

    def segment_checksum_sql(
        self,
        fingerprint_sql: str,
        dialect: Dialect,
        *,
        keyed: bool = False,
    ) -> str | None:
        checksum = dialect.segment_checksum("__hash", "__key" if keyed else None)
        if checksum is None:
            return None
        distinct = "count(DISTINCT __key)" if keyed else "count(*)"
        return (
            f"SELECT count(*) AS row_count, {distinct} AS distinct_keys, "
            f"{checksum} AS row_checksum FROM ({fingerprint_sql}) AS fingerprint"
        )

    def keyed_compare_sql(
        self,
        left_table: str,
        right_table: str,
        key_columns: Sequence[str] = (),
    ) -> str:
        left = f'"{left_table}"'
        right = f'"{right_table}"'
        raw_keys = "".join(
            f', COALESCE(l."{column}", r."{column}") AS "{column}"' for column in key_columns
        )
        return f"""
            SELECT
                COALESCE(l.__key, r.__key) AS __key{raw_keys},
                CASE
                    WHEN l.__key IS NULL THEN 'right_only'
                    WHEN r.__key IS NULL THEN 'left_only'
                    WHEN l.__hash IS DISTINCT FROM r.__hash THEN 'different'
                    ELSE 'identical'
                END AS __status
            FROM {left} l
            FULL OUTER JOIN {right} r
                ON l.__key IS NOT DISTINCT FROM r.__key
        """

    def keyless_compare_sql(self, left_table: str, right_table: str) -> str:
        left = f'"{left_table}"'
        right = f'"{right_table}"'
        return f"""
            WITH l AS (SELECT __hash, count(*) AS n FROM {left} GROUP BY __hash),
                 r AS (SELECT __hash, count(*) AS n FROM {right} GROUP BY __hash)
            SELECT
                COALESCE(l.__hash, r.__hash) AS __hash,
                l.n AS left_count,
                r.n AS right_count
            FROM l
            FULL OUTER JOIN r ON l.__hash IS NOT DISTINCT FROM r.__hash
            WHERE l.n IS DISTINCT FROM r.n
        """

    def different_keys_sql(self, compare_sql: str) -> str:
        return f"SELECT __key FROM ({compare_sql}) AS compared WHERE __status = 'different'"

    def drilldown_select_sql(
        self,
        ref: SourceRef,
        columns: Sequence[ColumnInfo],
        dialect: Dialect,
        chunk: Chunk | None = None,
        catalog: str | None = None,
    ) -> str:
        projection = ", ".join(dialect.quote(column.physical) for column in columns)
        sql = f"SELECT {projection} FROM {self.relation_sql(ref, dialect, catalog)}"
        where = self.where_sql(ref, chunk, dialect, columns)
        return f"{sql} WHERE {where}" if where else sql
