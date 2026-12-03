import datetime as dt
from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import ClassVar

from dqdiff.connectors.base import ColumnInfo


class Dialect(ABC):
    name: ClassVar[str]

    @abstractmethod
    def quote(self, identifier: str) -> str: ...

    def table_identifier(self, identifier: str) -> str:
        return identifier

    def query_alias(self, alias: str = "__dqdiff_relation") -> str:
        return f"AS {alias}"

    def limit_sql(self, sql: str, rows: int) -> str:
        return f"SELECT * FROM ({sql}) AS __dqdiff_limit LIMIT {rows}"

    def literal(self, value: object) -> str:
        if value is None:
            return "NULL"
        if isinstance(value, bool):
            return "1" if value else "0"
        if isinstance(value, (int, float)):
            return str(value)
        if isinstance(value, dt.datetime):
            return "'" + value.isoformat(sep=" ") + "'"
        if isinstance(value, (dt.date, dt.time)):
            return "'" + value.isoformat() + "'"
        return "'" + str(value).replace("'", "''") + "'"

    @abstractmethod
    def canonical_cast(self, expr: str, column: ColumnInfo) -> str: ...

    @abstractmethod
    def hash(self, expr: str, algorithm: str) -> str: ...

    @abstractmethod
    def concat(self, parts: Sequence[str], separator: str) -> str: ...

    @abstractmethod
    def row_hash(
        self,
        columns: Sequence[ColumnInfo],
        key: Sequence[str] | None,
        algorithm: str,
    ) -> str: ...

    @abstractmethod
    def key_expr(self, columns: Sequence[ColumnInfo]) -> str: ...

    @abstractmethod
    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None: ...
