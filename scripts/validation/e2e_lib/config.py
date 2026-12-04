import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from dqdiff.runtime.paths import parse_size

ENV_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
KNOWN_PAIRS = {"aws_hive", "aws_iceberg", "dlf_paimon", "maxcompute", "mssql"}
KNOWN_DATASETS = {"tpch", "tpcds", "tlc", "edge"}


class ConfigError(Exception):
    pass


def expand_env(value: Any, env: Mapping[str, str]) -> Any:
    if isinstance(value, dict):
        return {key: expand_env(item, env) for key, item in value.items()}
    if isinstance(value, list):
        return [expand_env(item, env) for item in value]
    if isinstance(value, tuple):
        return tuple(expand_env(item, env) for item in value)
    if not isinstance(value, str):
        return value

    def replace(match: re.Match[str]) -> str:
        name, default = match.group(1), match.group(2)
        if env.get(name):
            return env[name]
        if default is not None:
            return default
        raise ConfigError(f"missing environment variable: {name}")

    return ENV_RE.sub(replace, value)


class PairConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    source: str
    destination: str

    @model_validator(mode="after")
    def _known_connections(self) -> "PairConfig":
        if not self.id:
            raise ValueError("pair id must not be empty")
        for label, value in (("source", self.source), ("destination", self.destination)):
            if value not in KNOWN_PAIRS:
                raise ValueError(f"pair {self.id!r} has unknown {label}: {value!r}")
        return self


class RunConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    datasets: list[str] = Field(default_factory=lambda: ["tpch", "tpcds", "tlc", "edge"])
    benchmark: Path = Path("docs/validation/e2e-benchmark.md")
    artifacts: Path = Path(".dqdiff-e2e")
    keep: bool = False
    pairs: list[PairConfig]

    @model_validator(mode="after")
    def _known_datasets_and_pairs(self) -> "RunConfig":
        unknown = [dataset for dataset in self.datasets if dataset not in KNOWN_DATASETS]
        if unknown:
            raise ValueError(f"unknown datasets: {unknown}")
        seen: set[str] = set()
        for pair in self.pairs:
            if pair.id in seen:
                raise ValueError(f"duplicate pair id: {pair.id}")
            seen.add(pair.id)
        if not self.pairs:
            raise ValueError("at least one pair is required")
        return self


class AwsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    region: str
    bucket: str
    account_id: str = ""
    hive_database_prefix: str = "dqdiff_e2e"
    iceberg_namespace_prefix: str = "dqdiff_e2e"
    s3_prefix: str = "dqdiff-e2e"


class DlfConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    region: str
    catalog: str
    endpoint: str = ""
    oss_endpoint: str = ""


class MaxComputeConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project: str
    endpoint: str


class MssqlConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    runtime: str = "podman"
    image: str = "mcr.microsoft.com/mssql/server:2022-latest"
    port: int = 51433
    database: str = "dqdiff_e2e"
    user: str = "sa"
    password_env: str = "DQDIFF_MSSQL_PASSWORD"


class RuntimeOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    duckdb_memory_limit: str = "1GB"
    rss_guard_percent: int = 60
    threads: int = 4
    max_rows_per_chunk: int = 100_000
    max_temp_bytes: str = "2GB"
    temp_dir: Path = Path(".dqdiff-e2e/tmp")


class TpchOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    orders_sf: float = 0.001
    volume_lineitem_sf: float = 0.1


class TpcdsOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    store_sales_sf: float = 0.01


class TlcOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet"
    light_rows: int = 10_000
    volume_rows: int = 1_000_000


class EdgeOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    light_rows: int = 10_000


class DatasetsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tpch: TpchOptions = Field(default_factory=TpchOptions)
    tpcds: TpcdsOptions = Field(default_factory=TpcdsOptions)
    tlc: TlcOptions = Field(default_factory=TlcOptions)
    edge: EdgeOptions = Field(default_factory=EdgeOptions)


class HarnessConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run: RunConfig
    aws: AwsConfig
    dlf: DlfConfig
    maxcompute: MaxComputeConfig
    mssql: MssqlConfig = Field(default_factory=MssqlConfig)
    runtime: RuntimeOptions = Field(default_factory=RuntimeOptions)
    datasets: DatasetsConfig = Field(default_factory=DatasetsConfig)


def load_config(path: Path, env: Mapping[str, str] | None = None) -> HarnessConfig:
    values = env if env is not None else os.environ
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"cannot read config file: {path}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError("config file must contain a YAML object")
    expanded = expand_env(raw, values)
    try:
        config = HarnessConfig.model_validate(expanded)
    except ValidationError as exc:
        messages = []
        for error in exc.errors():
            location = ".".join(str(part) for part in error["loc"])
            messages.append(f"{location}: {error['msg']}")
        raise ConfigError("; ".join(messages)) from exc

    required = {
        "aws.region": config.aws.region,
        "aws.bucket": config.aws.bucket,
        "dlf.region": config.dlf.region,
        "dlf.catalog": config.dlf.catalog,
        "dlf.endpoint": config.dlf.endpoint,
        "maxcompute.project": config.maxcompute.project,
        "maxcompute.endpoint": config.maxcompute.endpoint,
        "mssql.image": config.mssql.image,
        "mssql.database": config.mssql.database,
        "mssql.user": config.mssql.user,
        "runtime.duckdb_memory_limit": config.runtime.duckdb_memory_limit,
        "runtime.max_temp_bytes": config.runtime.max_temp_bytes,
    }
    missing = [name for name, value in required.items() if not str(value).strip()]
    if missing:
        raise ConfigError(f"missing required config values: {', '.join(missing)}")
    if not 50 <= config.runtime.rss_guard_percent <= 90:
        raise ConfigError("runtime.rss_guard_percent must be between 50 and 90")
    if config.runtime.max_rows_per_chunk < 1:
        raise ConfigError("runtime.max_rows_per_chunk must be positive")
    if config.runtime.threads < 1:
        raise ConfigError("runtime.threads must be positive")
    limit = config.runtime.duckdb_memory_limit.strip()
    if limit.lower() == "unlimited":
        raise ConfigError("runtime.duckdb_memory_limit must not be unlimited")
    if limit.endswith("%"):
        try:
            percent = int(limit[:-1])
        except ValueError as exc:
            raise ConfigError("runtime.duckdb_memory_limit must be a size or percent") from exc
        if not 1 <= percent <= 50:
            raise ConfigError("runtime.duckdb_memory_limit percent must be between 1 and 50")
    else:
        try:
            size = parse_size(limit)
        except Exception as exc:
            raise ConfigError("runtime.duckdb_memory_limit must be a size or percent") from exc
        if size <= 0:
            raise ConfigError("runtime.duckdb_memory_limit must be positive")
    return config
