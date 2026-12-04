from collections.abc import Sequence

from dqdiff.connectors.base import ColumnLike
from dqdiff.dialects.base import Dialect


class TemplateDialect(Dialect):
    name = "template"

    def quote(self, identifier: str) -> str:
        raise NotImplementedError

    def canonical_cast(self, expr: str, column: ColumnLike) -> str:
        raise NotImplementedError

    def hash(self, expr: str, algorithm: str) -> str:
        raise NotImplementedError

    def concat(self, parts: Sequence[str], separator: str) -> str:
        raise NotImplementedError

    def row_hash(
        self,
        columns: Sequence[ColumnLike],
        key: Sequence[str] | None,
        algorithm: str,
    ) -> str:
        raise NotImplementedError

    def key_expr(self, columns: Sequence[ColumnLike]) -> str:
        raise NotImplementedError

    def segment_checksum(self, row_hash_sql: str, key_sql: str | None = None) -> str | None:
        raise NotImplementedError
