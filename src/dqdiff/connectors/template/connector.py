from collections.abc import Sequence

import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition


class TemplateConnector(Connector):
    dialect_name = "template"

    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        self.config = connection
        self.secrets = secrets

    def connect(self) -> None:
        raise NotImplementedError

    def close(self) -> None:
        raise NotImplementedError

    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]:
        raise NotImplementedError

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        raise NotImplementedError

    def estimate_rows(self, ref: SourceRef) -> int | None:
        raise NotImplementedError

    def execute_arrow(self, sql: str) -> pa.RecordBatchReader:
        raise NotImplementedError

    def scan_by_keys(
        self,
        ref: SourceRef,
        key_columns: Sequence[str],
        keys: pa.Table,
        columns: Sequence[str],
    ) -> pa.RecordBatchReader:
        raise NotImplementedError
