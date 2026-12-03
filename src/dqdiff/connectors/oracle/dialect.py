from collections.abc import Sequence

from dqdiff.connectors.base import ColumnInfo
from dqdiff.dialects.duckdb import DuckDBDialect, _decimal_scale, _type_tag


class OracleDialect(DuckDBDialect):
    name = "oracle"

    def limit_sql(self, sql: str, rows: int) -> str:
        return f"SELECT * FROM ({sql}) __dqdiff_limit FETCH FIRST {rows} ROWS ONLY"

    def hash(self, expr: str, algorithm: str) -> str:
        if algorithm == "md5":
            return f"LOWER(RAWTOHEX(STANDARD_HASH({expr}, 'MD5')))"
        if algorithm == "sha256":
            return f"LOWER(RAWTOHEX(STANDARD_HASH({expr}, 'SHA256')))"
        raise ValueError(f"unsupported hash algorithm: {algorithm}")

    def concat(self, parts: Sequence[str], separator: str) -> str:
        return f" || '{separator}' || ".join(parts)

    def _value(self, expr: str, column: ColumnInfo) -> str:
        tag = _type_tag(column)
        if tag == "i64":
            return f"TO_CHAR(CAST({expr} AS NUMBER(38)))"
        if tag == "dec":
            return f"TO_CHAR(CAST({expr} AS NUMBER(38, {_decimal_scale(column)})))"
        if tag == "f64":
            return (
                f"CASE WHEN {expr} = 0 THEN '0' "
                f"ELSE TO_CHAR(CAST({expr} AS BINARY_DOUBLE), 'TM9') END"
            )
        if tag == "date":
            return f"TO_CHAR({expr}, 'YYYY-MM-DD')"
        if tag == "ts":
            return f"TO_CHAR(CAST({expr} AS TIMESTAMP), 'YYYY-MM-DD HH24:MI:SS.FF6')"
        if tag == "bool":
            return f"CASE WHEN {expr} = 1 THEN '1' ELSE '0' END"
        if tag == "bin":
            return f"LOWER(RAWTOHEX({expr}))"
        return expr

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        return None
