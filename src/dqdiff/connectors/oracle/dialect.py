from collections.abc import Sequence

from dqdiff.connectors.base import ColumnInfo
from dqdiff.dialects.duckdb import DuckDBDialect, _decimal_scale, _type_tag


def _decimal_format(scale: int) -> str:
    integer_digits = 38 - scale
    if integer_digits <= 0:
        return "FM0." + "0" * scale
    integer_pattern = "9" * (integer_digits - 1) + "0"
    if scale == 0:
        return "FM" + integer_pattern
    return "FM" + integer_pattern + "." + "0" * scale


class OracleDialect(DuckDBDialect):
    name = "oracle"

    def table_identifier(self, identifier: str) -> str:
        return identifier.upper()

    def query_alias(self, alias: str = "__dqdiff_relation") -> str:
        return "dqdiff_relation"

    def limit_sql(self, sql: str, rows: int) -> str:
        return f'SELECT * FROM ({sql}) "__dqdiff_limit" FETCH FIRST {rows} ROWS ONLY'

    def hash(self, expr: str, algorithm: str) -> str:
        if algorithm == "md5":
            return f"LOWER(RAWTOHEX(STANDARD_HASH({expr}, 'MD5')))"
        if algorithm == "sha256":
            return f"LOWER(RAWTOHEX(STANDARD_HASH({expr}, 'SHA256')))"
        raise ValueError(f"unsupported hash algorithm: {algorithm}")

    def concat(self, parts: Sequence[str], separator: str) -> str:
        return f" || '{separator}' || ".join(parts)

    def _float_text(self, expr: str) -> str:
        value = f"CAST({expr} AS NUMBER)"
        return (
            f"CASE WHEN {expr} = 0 THEN '0' "
            f"ELSE REGEXP_REPLACE(LOWER(TRIM(TO_CHAR({value}, "
            f"'0.00000000000000EEEE'))), 'e[+]?(-?)0*([0-9]+)', 'e\\1\\2') END"
        )

    def _value(self, expr: str, column: ColumnInfo) -> str:
        tag = _type_tag(column)
        if tag == "i64":
            return f"TO_CHAR(CAST({expr} AS NUMBER(38)), '{_decimal_format(0)}')"
        if tag == "dec":
            scale = _decimal_scale(column)
            return f"TO_CHAR(CAST({expr} AS NUMBER(38, {scale})), '{_decimal_format(scale)}')"
        if tag == "f64":
            return self._float_text(expr)
        if tag == "date":
            return f"TO_CHAR({expr}, 'YYYY-MM-DD')"
        if tag == "ts":
            return f"TO_CHAR(CAST({expr} AS TIMESTAMP), 'YYYY-MM-DD HH24:MI:SS.FF6')"
        if tag == "bool":
            return f"CASE WHEN {expr} = 1 THEN '1' ELSE '0' END"
        if tag == "bin":
            return f"UPPER(RAWTOHEX({expr}))"
        return expr

    def key_expr(self, columns: Sequence[ColumnInfo]) -> str:
        parts = []
        for column in columns:
            expr = self.quote(column.physical)
            tag = _type_tag(column)
            value = self._value(expr, column)
            parts.append(
                f"CASE WHEN {expr} IS NULL THEN 'N|{tag}' "
                f"ELSE 'V|{tag}|' || LENGTH({value}) || ':' || {value} END"
            )
        return " || '||' || ".join(parts)

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        return None
