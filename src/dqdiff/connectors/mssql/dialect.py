from collections.abc import Sequence

from dqdiff.connectors.base import ColumnInfo
from dqdiff.dialects.duckdb import DuckDBDialect, _decimal_scale, _type_tag

UTF8 = "Latin1_General_100_CI_AS_SC_UTF8"


class MSSQLDialect(DuckDBDialect):
    name = "tsql"

    def quote(self, identifier: str) -> str:
        return "[" + identifier.replace("]", "]]") + "]"

    def limit_sql(self, sql: str, rows: int) -> str:
        if " ORDER BY " in f" {sql.upper()} ":
            return f"{sql} OFFSET 0 ROWS FETCH NEXT {rows} ROWS ONLY"
        return f"SELECT TOP {rows} * FROM ({sql}) AS __dqdiff_limit"

    def hash(self, expr: str, algorithm: str) -> str:
        if algorithm == "md5":
            return f"LOWER(CONVERT(VARCHAR(32), HASHBYTES('MD5', {expr}), 2))"
        if algorithm == "sha256":
            return f"LOWER(CONVERT(VARCHAR(64), HASHBYTES('SHA2_256', {expr}), 2))"
        raise ValueError(f"unsupported hash algorithm: {algorithm}")

    def concat(self, parts: Sequence[str], separator: str) -> str:
        if len(parts) == 1:
            return parts[0]
        values = f", '{separator}', ".join(parts)
        return f"CONCAT({values})"

    def _float_text(self, expr: str) -> str:
        value = f"CAST({expr} AS FLOAT)"
        return (
            f"CASE WHEN {value} = 0 THEN '0' "
            f"WHEN {value} <> {value} THEN 'nan' "
            f"ELSE REPLACE(LOWER(CONVERT(VARCHAR(64), "
            f"FORMAT({value}, '0.00000000000000e+0', 'en-US')) COLLATE {UTF8}), "
            f"'e+', 'e') END"
        )

    def _value(self, expr: str, column: ColumnInfo) -> str:
        tag = _type_tag(column)
        if tag == "i64":
            return f"CONVERT(VARCHAR(40), CAST({expr} AS BIGINT))"
        if tag == "dec":
            return f"CONVERT(VARCHAR(50), CAST({expr} AS DECIMAL(38, {_decimal_scale(column)})))"
        if tag == "f64":
            return self._float_text(expr)
        if tag == "date":
            return f"CONVERT(VARCHAR(10), {expr}, 23)"
        if tag == "ts":
            return (
                f"CONVERT(VARCHAR(32), FORMAT({expr}, 'yyyy-MM-dd HH:mm:ss.ffffff', "
                f"'en-US')) COLLATE {UTF8}"
            )
        if tag == "bool":
            return f"CASE WHEN {expr} THEN '1' ELSE '0' END"
        if tag == "bin":
            return f"UPPER(CONVERT(VARCHAR(MAX), {expr}, 2))"
        return f"CONVERT(VARCHAR(MAX), {expr}) COLLATE {UTF8}"

    def key_expr(self, columns: Sequence[ColumnInfo]) -> str:
        parts = []
        for column in columns:
            expr = self.quote(column.physical)
            tag = _type_tag(column)
            value = self._value(expr, column)
            parts.append(
                f"CASE WHEN {expr} IS NULL THEN 'N|{tag}' "
                f"ELSE CONCAT('V|{tag}|', LEN({value} + 'x') - 1, ':', {value}) END"
            )
        return self.concat(parts, "||")

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        return None
