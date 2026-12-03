import re
from collections.abc import Sequence

from dqdiff.connectors.base import ColumnInfo
from dqdiff.dialects.base import Dialect
from dqdiff.errors import UnsupportedTypeError

DECIMAL_RE = re.compile(r"DECIMAL\((\d+),\s*(\d+)\)")


def _type_tag(column: ColumnInfo) -> str:
    type_name = column.type_name.upper()
    if type_name.startswith("DECIMAL"):
        return "dec"
    if type_name.startswith(
        (
            "TINYINT",
            "SMALLINT",
            "INTEGER",
            "BIGINT",
            "HUGEINT",
            "UTINYINT",
            "USMALLINT",
            "UINTEGER",
            "UBIGINT",
            "UHUGEINT",
        )
    ):
        return "i64"
    if type_name.startswith(("DOUBLE", "FLOAT", "REAL")):
        return "f64"
    if type_name == "DATE":
        return "date"
    if type_name.startswith("TIMESTAMP"):
        return "ts"
    if type_name.startswith("BOOL"):
        return "bool"
    if type_name.startswith(("BLOB", "BINARY", "VARBINARY", "LARGE_BINARY")):
        return "bin"
    if type_name.startswith(("VARCHAR", "CHAR", "TEXT", "STRING", "LARGE_STRING")):
        return "str"
    raise UnsupportedTypeError(f"unsupported DuckDB type: {column.type_name}")


def _decimal_scale(column: ColumnInfo) -> int:
    match = DECIMAL_RE.search(column.type_name.upper())
    return int(match.group(2)) if match else 0


class DuckDBDialect(Dialect):
    name = "duckdb"

    def quote(self, identifier: str) -> str:
        return '"' + identifier.replace('"', '""') + '"'

    def hash(self, expr: str, algorithm: str) -> str:
        if algorithm == "md5":
            return f"md5({expr})"
        if algorithm == "sha256":
            return f"sha256({expr})"
        raise ValueError(f"unsupported hash algorithm: {algorithm}")

    def concat(self, parts: Sequence[str], separator: str) -> str:
        return f"concat_ws('{separator}', {', '.join(parts)})"

    def _float_text(self, expr: str) -> str:
        value = f"CAST({expr} AS DOUBLE)"
        return (
            f"CASE WHEN {value} = 0 THEN '0' "
            f"WHEN isnan({value}) THEN 'nan' "
            f"WHEN isinf({value}) THEN CASE WHEN {value} < 0 THEN '-inf' ELSE 'inf' END "
            f"ELSE regexp_replace(printf('%.14e', {value}), "
            f"'e\\+?(-?)0*([0-9]+)', 'e\\1\\2') END"
        )

    def _value(self, expr: str, column: ColumnInfo) -> str:
        tag = _type_tag(column)
        if tag == "i64":
            return f"CAST({expr} AS VARCHAR)"
        if tag == "dec":
            return f"CAST(CAST({expr} AS DECIMAL(38, {_decimal_scale(column)})) AS VARCHAR)"
        if tag == "f64":
            return self._float_text(expr)
        if tag == "date":
            return f"strftime({expr}, '%Y-%m-%d')"
        if tag == "ts":
            return f"strftime({expr}, '%Y-%m-%d %H:%M:%S.%f')"
        if tag == "bool":
            return f"CASE WHEN {expr} THEN '1' ELSE '0' END"
        if tag == "bin":
            return f"upper(hex({expr}))"
        return expr

    def canonical_cast(self, expr: str, column: ColumnInfo) -> str:
        return f"concat('V|{_type_tag(column)}|', {self._value(expr, column)})"

    def row_hash(
        self,
        columns: Sequence[ColumnInfo],
        key: Sequence[str] | None,
        algorithm: str,
    ) -> str:
        key_names = set(key or ())
        parts = []
        for column in columns:
            if column.name in key_names:
                continue
            expr = self.quote(column.physical)
            tag = _type_tag(column)
            null_hash = self.hash(f"'N|{tag}'", algorithm)
            value_hash = self.hash(self.canonical_cast(expr, column), algorithm)
            parts.append(f"CASE WHEN {expr} IS NULL THEN {null_hash} ELSE {value_hash} END")
        if not parts:
            raise UnsupportedTypeError("row hash has no compared columns")
        return self.hash(self.concat(parts, "|"), algorithm)

    def key_expr(self, columns: Sequence[ColumnInfo]) -> str:
        parts = []
        for column in columns:
            expr = self.quote(column.physical)
            tag = _type_tag(column)
            value = self._value(expr, column)
            parts.append(
                f"CASE WHEN {expr} IS NULL THEN 'N|{tag}' "
                f"ELSE concat('V|{tag}|', length({value}), ':', {value}) END"
            )
        if not parts:
            raise UnsupportedTypeError("key has no columns")
        return self.concat(parts, "||")

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        if key_sql is not None:
            row_hash_sql = f"md5(concat_ws('|', {key_sql}, {row_hash_sql}))"
        return f"sum(('0x' || substr({row_hash_sql}, 1, 9))::BIGINT)"
