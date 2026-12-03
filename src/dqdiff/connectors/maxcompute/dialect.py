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
            f"CASE WHEN {expr} = 0 THEN '0' WHEN ISNAN({expr}) THEN 'nan' "
            f"ELSE CONCAT(CASE WHEN {expr} < 0 THEN '-' ELSE '' END, "
            f"FORMAT_NUMBER({final_mantissa}, 14), 'e', TO_CHAR({final_exponent})) END"
        )

    def _value(self, expr: str, column: ColumnInfo) -> str:
        tag = _type_tag(column)
        if tag == "dec":
            scale = _decimal_scale(column)
            return f"REPLACE(FORMAT_NUMBER(CAST({expr} AS DECIMAL(38, {scale})), {scale}), ',', '')"
        if tag == "f64":
            return self._float_text(expr)
        if tag == "date":
            return f"DATE_FORMAT({expr}, 'yyyy-MM-dd')"
        if tag == "ts":
            fmt = "'%Y-%m-%d %H:%M:%E6S'"
            if (getattr(column, "native_type", "") or "").lower() == "datetime":
                return f"TO_CHAR({expr}, {fmt})"
            return f"TO_CHAR({expr}, {fmt}, 'UTC')"
        if tag == "bool":
            return f"CASE WHEN {expr} THEN '1' ELSE '0' END"
        if tag == "bin":
            return f"UPPER(HEX({expr}))"
        return f"CAST({expr} AS STRING)"

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        return None
