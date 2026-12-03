from collections.abc import Sequence

from dqdiff.connectors.base import ColumnInfo
from dqdiff.dialects.duckdb import DuckDBDialect, _decimal_scale, _type_tag


class MaxComputeDialect(DuckDBDialect):
    name = "maxcompute"

    def quote(self, identifier: str) -> str:
        return "`" + identifier.replace("`", "``") + "`"

    def hash(self, expr: str, algorithm: str) -> str:
        if algorithm == "md5":
            return f"MD5({expr})"
        if algorithm == "sha256":
            return f"SHA2({expr}, 256)"
        raise ValueError(f"unsupported hash algorithm: {algorithm}")

    def concat(self, parts: Sequence[str], separator: str) -> str:
        return f"concat({f', {separator!r}, '.join(parts)})"

    def _value(self, expr: str, column: ColumnInfo) -> str:
        tag = _type_tag(column)
        if tag == "dec":
            return f"CAST(CAST({expr} AS DECIMAL(38, {_decimal_scale(column)})) AS STRING)"
        if tag == "f64":
            return f"CASE WHEN {expr} = 0 THEN '0' ELSE CAST(CAST({expr} AS DOUBLE) AS STRING) END"
        if tag == "date":
            return f"DATE_FORMAT({expr}, 'yyyy-MM-dd')"
        if tag == "ts":
            return f"DATE_FORMAT(DATEADD({expr}, -8, 'hh'), 'yyyy-MM-dd HH:mm:ss.SSSSSS')"
        if tag == "bool":
            return f"CASE WHEN {expr} THEN '1' ELSE '0' END"
        if tag == "bin":
            return f"UPPER(HEX({expr}))"
        return f"CAST({expr} AS STRING)"

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        return None
