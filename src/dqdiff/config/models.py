from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

CONNECTOR_TYPES = frozenset(
    {
        "fake",
        "glue_hive",
        "glue_iceberg",
        "maxcompute",
        "paimon",
        "mssql",
        "oracle",
        "postgres",
        "mysql",
    }
)
CONNECTOR_ALIASES = {"dlf_paimon": "paimon"}
Mode = Literal["schema_only", "tiered", "exact", "keyless"]


class SourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    connection: str
    database: str | None = None
    table: str | None = None
    query: str | None = None
    where: str | None = None

    @model_validator(mode="after")
    def _one_of_table_or_query(self) -> "SourceRef":
        if (self.table is None) == (self.query is None):
            raise ValueError("exactly one of table or query is required")
        return self


class CompareOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    require_matching_columns: bool = True
    upcast_types: bool = False
    numeric_tolerance: float | None = None
    timestamp_precision: str | None = None
    null_equals_empty: bool = False
    columns: list[str] | None = None
    ignore: list[str] = Field(default_factory=list)
    context: list[str] = Field(default_factory=list)
    allow_schema_mismatch: bool = False


class TableMapping(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    source: SourceRef
    destination: SourceRef
    key: list[str] | None = None
    column_map: dict[str, str] = Field(default_factory=dict)
    exclude_columns: list[str] = Field(default_factory=list)
    chunk_by: str | None = None
    mode: Mode = "tiered"
    single_chunk: bool = False
    compare: CompareOptions = Field(default_factory=CompareOptions)

    @field_validator("key", mode="before")
    @classmethod
    def _coerce_key(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [value]
        return value

    @model_validator(mode="after")
    def _validate_key_and_mode(self) -> "TableMapping":
        if self.key == []:
            raise ValueError("key must not be empty")
        if self.key is None and self.mode == "exact":
            raise ValueError("exact mode requires a key")
        if self.key is not None and self.mode == "keyless":
            raise ValueError("keyless mode cannot have a key")
        if self.key and set(self.key) & set(self.exclude_columns):
            raise ValueError("key cannot be excluded")
        return self

    @property
    def effective_mode(self) -> Mode:
        return "keyless" if self.key is None else self.mode


class RuntimeConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    duckdb_memory_limit: str = "40%"
    rss_guard_percent: int = 70
    threads: int = 4
    max_rows_per_chunk: int = 2_000_000
    temp_dir: Path = Path(".dqdiff-tmp")
    max_temp_bytes: str = "50GB"
    retention: Literal["ephemeral"] = "ephemeral"
    hash_function: Literal["md5", "sha256"] = "md5"
    hash_version: int = 2
    segment_prepass: bool = True


class ConnectionConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str
    options: dict[str, Any] = Field(default_factory=dict)


class TableDefaults(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str | None = None
    mode: Mode = "tiered"
    compare: CompareOptions = Field(default_factory=CompareOptions)


class MappingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    connections: dict[str, ConnectionConfig]
    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)
    defaults: TableDefaults = Field(default_factory=TableDefaults)
    tables: list[TableMapping]
