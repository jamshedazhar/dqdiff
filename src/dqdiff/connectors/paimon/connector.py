from collections.abc import Sequence
from typing import Any

import pyarrow as pa

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector, Partition
from dqdiff.connectors.paimon.submit_query import PaimonSubmitQueryExecutor, QueryStatus
from dqdiff.connectors.query import columns_from_query, query_table_sql
from dqdiff.connectors.shared import batched_in_scan
from dqdiff.errors import DqdiffError


def literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    return "'" + str(value).replace("'", "''") + "'"


def stream_reader(result: Any) -> pa.RecordBatchReader:
    if hasattr(result, "read_all"):
        return result
    return pa.RecordBatchReader.from_batches(result.schema, result)


def arrow_table(result: object) -> pa.Table:
    if isinstance(result, pa.Table):
        return result
    if isinstance(result, pa.RecordBatchReader):
        return result.read_all()
    if hasattr(result, "to_arrow_table"):
        return result.to_arrow_table()
    if hasattr(result, "collect"):
        result = result.collect()
    if isinstance(result, pa.Table):
        return result
    return pa.Table.from_batches(list(result))


class PaimonConnector(Connector):
    dialect_name = "paimon"

    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        self.config = connection
        self.secrets = secrets
        self._context = None
        self._executor: PaimonSubmitQueryExecutor | None = None

    @property
    def query_engine(self) -> str:
        engine = self.config.options.get("query_engine", "datafusion")
        if engine not in {"datafusion", "submit_query"}:
            raise DqdiffError(f"unknown Paimon query_engine: {engine}")
        return engine

    def _options(self) -> dict[str, str]:
        options = {
            "metastore": "rest",
            "uri": str(self.config.options.get("endpoint", "")),
            "warehouse": str(self.config.options.get("catalog", "")),
            "token.provider": "dlf",
            "dlf.region": str(self.config.options.get("region", "")),
        }
        if self.secrets.get("access_key_id"):
            options["dlf.access-key-id"] = self.secrets["access_key_id"]
        if self.secrets.get("access_key_secret"):
            options["dlf.access-key-secret"] = self.secrets["access_key_secret"]
        if self.config.options.get("token"):
            options["token"] = str(self.config.options["token"])
        if self.config.options.get("oss_endpoint"):
            options["dlf.oss-endpoint"] = str(self.config.options["oss_endpoint"])
        return options

    def connect(self) -> None:
        if self.query_engine == "submit_query":
            self._executor = self._build_executor()
            return
        from pypaimon import CatalogFactory, SQLContext

        options = self._options()
        CatalogFactory.create(options)
        context = SQLContext()
        context.register_catalog("paimon", options)
        context.set_current_catalog("paimon")
        self._context = context

    def _build_executor(self) -> PaimonSubmitQueryExecutor:
        from alibabacloud_dlfnext20250310 import models
        from alibabacloud_dlfnext20250310.client import Client
        from alibabacloud_tea_openapi import models as open_api_models

        region = str(self.config.options.get("region", ""))
        endpoint = str(self.config.options.get("sdk_endpoint", f"dlfnext.{region}.aliyuncs.com"))
        sdk = Client(
            open_api_models.Config(
                access_key_id=self.secrets.get("access_key_id", ""),
                access_key_secret=self.secrets.get("access_key_secret", ""),
                region_id=region,
                endpoint=endpoint,
            )
        )
        catalog = str(self.config.options.get("catalog", ""))
        database = str(self.config.options.get("database", ""))
        limit = int(self.config.options.get("submit_query_limit", 10_000))

        def submit(sql: str) -> str:
            response = sdk.submit_query(
                models.SubmitQueryRequest(
                    sql=sql,
                    default_catalog=catalog,
                    default_database=database,
                    limit=limit,
                )
            )
            query_id = response.body.query_id
            if not query_id:
                raise DqdiffError("DLF SubmitQuery returned no query id")
            return query_id

        def status(query_id: str) -> QueryStatus:
            body = sdk.get_query(query_id, models.GetQueryRequest()).body
            state = body.status or ""
            if state == "COMPLETED":
                url = next(
                    (result.download_url for result in body.results or [] if result.download_url),
                    None,
                )
                return QueryStatus(state, download_url=url)
            if state in {"FAILED", "CANCELLED", "CANCELED"}:
                error = next(
                    (result.error_code for result in body.results or [] if result.error_code),
                    None,
                )
                return QueryStatus(state, error=error)
            return QueryStatus(state)

        return PaimonSubmitQueryExecutor(submit, status, limit=limit)

    def close(self) -> None:
        self._context = None
        self._executor = None

    def _table_ref(self, ref: SourceRef) -> str:
        parts = [ref.database or self.config.options.get("database"), ref.table]
        return ".".join(f'"{part}"' for part in parts if part)

    def get_columns(self, ref: SourceRef) -> list[ColumnInfo]:
        if ref.query is not None:
            return columns_from_query(self, ref)
        table = self.execute_arrow(f"SELECT * FROM {self._table_ref(ref)} LIMIT 0").read_all()
        return [ColumnInfo(field.name, str(field.type), field.nullable) for field in table.schema]

    def list_partitions(self, ref: SourceRef) -> list[Partition]:
        return []

    def estimate_rows(self, ref: SourceRef) -> int | None:
        return None

    def execute_arrow(self, sql: str) -> pa.RecordBatchReader:
        if self._executor is not None:
            return self._executor.execute(sql).to_reader()
        if self._context is None:
            raise RuntimeError("connector is not connected")
        stream = getattr(self._context, "sql_stream", None)
        if stream is not None:
            return stream_reader(stream(sql))
        return arrow_table(self._context.sql(sql)).to_reader()

    def scan_by_keys(
        self,
        ref: SourceRef,
        key_columns: Sequence[str],
        keys: pa.Table,
        columns: Sequence[str],
    ) -> pa.RecordBatchReader:
        if ref.table is None and ref.query is None:
            raise ValueError("table or query reference is required")
        relation = query_table_sql(ref) if ref.query is not None else self._table_ref(ref)
        return batched_in_scan(
            self.execute_arrow,
            relation,
            key_columns,
            keys,
            columns,
            quote=lambda column: f'"{column}"',
            batch_size=int(self.config.options.get("key_batch_size", 1_000)),
            literal=literal,
        )
