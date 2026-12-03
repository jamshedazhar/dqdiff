from collections.abc import Sequence

from dqdiff.connectors.base import ColumnInfo
from dqdiff.dialects.duckdb import DuckDBDialect, _decimal_scale, _type_tag


class PaimonDialect(DuckDBDialect):
    name = "paimon"

    def hash(self, expr: str, algorithm: str) -> str:
        if algorithm == "md5":
            return f"md5({expr})"
        if algorithm == "sha256":
            return f"sha256({expr})"
        raise ValueError(f"unsupported hash algorithm: {algorithm}")

    def concat(self, parts: Sequence[str], separator: str) -> str:
        values = f", {separator!r}, ".join(parts)
        return f"concat({values})"

    def _value(self, expr: str, column: ColumnInfo) -> str:
        tag = _type_tag(column)
        if tag == "dec":
            return f"CAST(CAST({expr} AS DECIMAL(38, {_decimal_scale(column)})) AS VARCHAR)"
        if tag == "f64":
            return f"CASE WHEN {expr} = 0 THEN '0' ELSE CAST(CAST({expr} AS DOUBLE) AS VARCHAR) END"
        if tag == "date":
            return f"date_format({expr}, '%Y-%m-%d')"
        if tag == "ts":
            return f"date_format({expr}, '%Y-%m-%d %H:%M:%S%.6f')"
        if tag == "bool":
            return f"CASE WHEN {expr} THEN '1' ELSE '0' END"
        if tag == "bin":
            return f"upper(encode({expr}, 'hex'))"
        return f"CAST({expr} AS VARCHAR)"

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        return None
