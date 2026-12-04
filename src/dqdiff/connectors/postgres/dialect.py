from dqdiff.connectors.base import ColumnLike
from dqdiff.dialects.duckdb import DuckDBDialect, _decimal_scale, _type_tag


class PostgresDialect(DuckDBDialect):
    name = "postgres"

    def hash(self, expr: str, algorithm: str) -> str:
        if algorithm == "md5":
            return f"md5({expr})"
        if algorithm == "sha256":
            return f"encode(sha256(convert_to({expr}, 'UTF8')), 'hex')"
        raise ValueError(f"unsupported hash algorithm: {algorithm}")

    def _float_text(self, expr: str) -> str:
        value = f"CAST({expr} AS DOUBLE PRECISION)"
        return (
            f"CASE WHEN {value} = 0 THEN '0' "
            f"WHEN {value}::text = 'NaN' THEN 'nan' "
            f"WHEN {value}::text = 'Infinity' THEN 'inf' "
            f"WHEN {value}::text = '-Infinity' THEN '-inf' "
            f"ELSE regexp_replace(trim(to_char({value}, '0.00000000000000EEEE')), "
            f"'e\\+?(-?)0*([0-9]+)', 'e\\1\\2') END"
        )

    def _value(self, expr: str, column: ColumnLike) -> str:
        tag = _type_tag(column)
        if tag == "dec":
            return f"CAST(CAST({expr} AS NUMERIC(38, {_decimal_scale(column)})) AS TEXT)"
        if tag == "f64":
            return self._float_text(expr)
        if tag == "date":
            return f"to_char({expr}, 'YYYY-MM-DD')"
        if tag == "ts":
            return f"to_char({expr}, 'YYYY-MM-DD HH24:MI:SS.US')"
        if tag == "bool":
            return f"CASE WHEN {expr} THEN '1' ELSE '0' END"
        if tag == "bin":
            return f"upper(encode({expr}, 'hex'))"
        return f"CAST({expr} AS TEXT)"

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        if key_sql is not None:
            row_hash_sql = f"md5(concat_ws('|', {key_sql}, {row_hash_sql}))"
        return f"sum(('x' || substr({row_hash_sql}, 1, 9))::bit(36)::bigint)"
