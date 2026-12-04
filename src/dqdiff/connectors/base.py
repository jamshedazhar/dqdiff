from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from typing import ClassVar, Protocol

import pyarrow as pa

from dqdiff.config.models import SourceRef


class ColumnLike(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def type_name(self) -> str: ...

    @property
    def nullable(self) -> bool: ...

    @property
    def physical(self) -> str: ...


@dataclass(frozen=True)
class ColumnInfo:
    name: str
    type_name: str
    nullable: bool = True
    physical_name: str | None = None
    native_type: str | None = None

    @property
    def physical(self) -> str:
        return self.physical_name or self.name


@dataclass(frozen=True)
class Partition:
    values: dict[str, str]


class Connector(ABC):
    dialect_name: ClassVar[str]

    @property
    def catalog_prefix(self) -> str | None:
        return None

    @abstractmethod
    def connect(self) -> None: ...

    @abstractmethod
    def close(self) -> None: ...

    @abstractmethod
    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]: ...

    @abstractmethod
    def list_partitions(self, ref: SourceRef) -> list[Partition]: ...

    @abstractmethod
    def estimate_rows(self, ref: SourceRef) -> int | None: ...

    @abstractmethod
    def execute_arrow(self, sql: str) -> pa.RecordBatchReader: ...

    @abstractmethod
    def scan_by_keys(
        self,
        ref: SourceRef,
        key_columns: Sequence[str],
        keys: pa.Table,
        columns: Sequence[str],
    ) -> pa.RecordBatchReader: ...
