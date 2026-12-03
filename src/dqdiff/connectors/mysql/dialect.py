from collections.abc import Sequence

from dqdiff.connectors.base import ColumnInfo
from dqdiff.dialects.duckdb import DuckDBDialect, _decimal_scale, _type_tag


class MySQLDialect(DuckDBDialect):
    name = "mysql"

    def quote(self, identifier: str) -> str:
        return "`" + identifier.replace("`", "``") + "`"

    def literal(self, value: object) -> str:
        if isinstance(value, str):
            return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'"
        return super().literal(value)

    def hash(self, expr: str, algorithm: str) -> str:
        if algorithm == "md5":
            return f"MD5({expr})"
        if algorithm == "sha256":
            return f"SHA2({expr}, 256)"
        raise ValueError(f"unsupported hash algorithm: {algorithm}")

    def concat(self, parts: Sequence[str], separator: str) -> str:
        return f"CONCAT_WS('{separator}', {', '.join(parts)})"

    def _float_text(self, expr: str) -> str:
        absolute = f"ABS({expr})"
        exponent = f"FLOOR(LOG10({absolute}))"
        mantissa = f"({absolute} / POW(10.0, {exponent}))"
        adjusted_exp = (
            f"(CASE WHEN {mantissa} < 1 THEN {exponent} - 1 "
            f"WHEN {mantissa} >= 10 THEN {exponent} + 1 ELSE {exponent} END)"
        )
        adjusted = (
            f"(CASE WHEN {mantissa} < 1 THEN {mantissa} * 10 "
            f"WHEN {mantissa} >= 10 THEN {mantissa} / 10 ELSE {mantissa} END)"
        )
        rounded = f"ROUND({adjusted}, 14)"
        final_mantissa = f"(CASE WHEN {rounded} >= 10 THEN {rounded} / 10 ELSE {rounded} END)"
        final_exponent = (
            f"(CASE WHEN {rounded} >= 10 THEN {adjusted_exp} + 1 ELSE {adjusted_exp} END)"
        )
        return (
            f"CASE WHEN {expr} = 0 THEN '0' "
            f"ELSE CONCAT(CASE WHEN {expr} < 0 THEN '-' ELSE '' END, "
            f"FORMAT({final_mantissa}, 14), 'e', CAST({final_exponent} AS CHAR)) END"
        )

    def _value(self, expr: str, column: ColumnInfo) -> str:
        tag = _type_tag(column)
        if tag == "dec":
            return f"CAST(CAST({expr} AS DECIMAL(38, {_decimal_scale(column)})) AS CHAR)"
        if tag == "f64":
            return self._float_text(expr)
        if tag == "date":
            return f"DATE_FORMAT({expr}, '%Y-%m-%d')"
        if tag == "ts":
            return f"DATE_FORMAT({expr}, '%Y-%m-%d %H:%i:%s.%f')"
        if tag == "bool":
            return f"CASE WHEN {expr} THEN '1' ELSE '0' END"
        if tag == "bin":
            return f"UPPER(HEX({expr}))"
        return f"CAST({expr} AS CHAR)"

    def key_expr(self, columns: Sequence[ColumnInfo]) -> str:
        parts = []
        for column in columns:
            expr = self.quote(column.physical)
            tag = _type_tag(column)
            value = self._value(expr, column)
            parts.append(
                f"CASE WHEN {expr} IS NULL THEN 'N|{tag}' "
                f"ELSE CONCAT('V|{tag}|', CHAR_LENGTH({value}), ':', {value}) END"
            )
        return self.concat(parts, "||")

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        if key_sql is not None:
            row_hash_sql = f"MD5(CONCAT_WS('|', {key_sql}, {row_hash_sql}))"
        return f"SUM(CONV(SUBSTR({row_hash_sql}, 1, 9), 16, 10))"
