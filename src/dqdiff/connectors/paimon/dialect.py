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

    def _float_text(self, expr: str) -> str:
        absolute = f"abs({expr})"
        exponent = f"floor(log10({absolute}))"
        mantissa = f"({absolute} / pow(10.0, {exponent}))"
        adjusted_exp = (
            f"(case when {mantissa} < 1 then {exponent} - 1 "
            f"when {mantissa} >= 10 then {exponent} + 1 else {exponent} end)"
        )
        adjusted = (
            f"(case when {mantissa} < 1 then {mantissa} * 10 "
            f"when {mantissa} >= 10 then {mantissa} / 10 else {mantissa} end)"
        )
        rounded = f"round({adjusted}, 14)"
        final_mantissa = f"(case when {rounded} >= 10 then {rounded} / 10 else {rounded} end)"
        final_exponent = (
            f"(case when {rounded} >= 10 then {adjusted_exp} + 1 else {adjusted_exp} end)"
        )
        text = f"cast({final_mantissa} as varchar)"
        dot = f"strpos({text}, '.')"
        fraction = f"case when {dot} = 0 then '' else substr({text}, {dot} + 1) end"
        padded = (
            f"concat(case when {dot} = 0 then {text} || '.' else {text} end, "
            f"repeat('0', 14 - length({fraction})))"
        )
        return (
            f"case when {expr} = 0 then '0' when isnan({expr}) then 'nan' "
            f"else concat(case when {expr} < 0 then '-' else '' end, {padded}, "
            f"'e', cast({final_exponent} as varchar)) end"
        )

    def _value(self, expr: str, column: ColumnInfo) -> str:
        tag = _type_tag(column)
        if tag == "dec":
            return f"CAST(CAST({expr} AS DECIMAL(38, {_decimal_scale(column)})) AS VARCHAR)"
        if tag == "f64":
            return self._float_text(expr)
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
