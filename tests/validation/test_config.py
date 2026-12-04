from pathlib import Path

import pytest

DEFAULT_CONFIG = """
run:
  benchmark: docs/validation/e2e-benchmark.md
  artifacts: .dqdiff-e2e
  pairs:
    - {id: mssql_to_hive, source: mssql, destination: aws_hive}
    - {id: mssql_to_paimon, source: mssql, destination: dlf_paimon}
aws:
  region: ap-southeast-1
  bucket: ${DQDIFF_GLUE_BUCKET}
  account_id: ""
  hive_database_prefix: dqdiff_e2e
  iceberg_namespace_prefix: dqdiff_e2e
  s3_prefix: dqdiff-e2e
dlf:
  region: ap-southeast-1
  catalog: ${DQDIFF_PAIMON_CATALOG}
  endpoint: https://dlfnext.ap-southeast-1.aliyuncs.com
  oss_endpoint: oss-ap-southeast-1.aliyuncs.com
maxcompute:
  project: ${DQDIFF_MAXCOMPUTE_PROJECT}
  endpoint: https://service.ap-southeast-1.maxcompute.aliyun.com/api
mssql:
  runtime: podman
  image: mcr.microsoft.com/mssql/server:2022-latest
  port: 51433
  database: dqdiff_e2e
  user: sa
  password_env: DQDIFF_MSSQL_PASSWORD
runtime:
  duckdb_memory_limit: 1GB
  rss_guard_percent: 60
  threads: 4
  max_rows_per_chunk: 100000
  max_temp_bytes: 2GB
  temp_dir: .dqdiff-e2e/tmp
datasets:
  tpch:
    orders_sf: 0.001
    volume_lineitem_sf: 0.1
  tpcds:
    store_sales_sf: 0.01
  tlc:
    url: https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet
    light_rows: 10000
    volume_rows: 1000000
  edge:
    light_rows: 10000
""".strip()

DUMMY_ENV = {
    "DQDIFF_GLUE_BUCKET": "bucket",
    "DQDIFF_PAIMON_CATALOG": "catalog",
    "DQDIFF_MAXCOMPUTE_PROJECT": "project",
}


def test_expands_required_and_defaulted_env():
    from e2e_lib.config import expand_env

    result = expand_env(
        {"bucket": "${BUCKET}", "region": "${REGION:-ap-southeast-1}"},
        {"BUCKET": "demo-bucket"},
    )

    assert result == {"bucket": "demo-bucket", "region": "ap-southeast-1"}


def test_missing_required_env_names_the_variable():
    from e2e_lib.config import ConfigError, expand_env

    with pytest.raises(ConfigError, match="MISSING_BUCKET"):
        expand_env("${MISSING_BUCKET}", {})


def test_duplicate_pair_ids_are_rejected(tmp_path):
    from e2e_lib.config import ConfigError, load_config

    path = tmp_path / "e2e.yaml"
    path.write_text(DEFAULT_CONFIG.replace("mssql_to_paimon", "mssql_to_hive"), encoding="utf-8")
    with pytest.raises(ConfigError, match="duplicate pair"):
        load_config(path, DUMMY_ENV)


def test_shipped_config_has_seven_pairs_and_defaults():
    from e2e_lib.config import load_config

    config = load_config(Path("scripts/validation/e2e_config.yaml"), DUMMY_ENV)

    assert len(config.run.pairs) == 7
    assert config.runtime.duckdb_memory_limit == "1GB"
    assert config.runtime.rss_guard_percent == 60
    assert config.datasets.tpch.volume_lineitem_sf == 0.1
    assert config.datasets.tpcds.store_sales_sf == 0.01
    assert config.datasets.tlc.volume_rows == 1_000_000


def test_default_workers_and_target_minutes():
    from e2e_lib.config import load_config

    config = load_config(Path("scripts/validation/e2e_config.yaml"), DUMMY_ENV)

    assert config.run.workers == 4
    assert config.run.target_minutes == 15


def test_invalid_worker_count_is_rejected(tmp_path):
    from e2e_lib.config import ConfigError, load_config

    path = tmp_path / "e2e.yaml"
    path.write_text(DEFAULT_CONFIG.replace("  benchmark:", "  workers: 0\n  benchmark:"), encoding="utf-8")
    with pytest.raises(ConfigError, match="workers"):
        load_config(path, DUMMY_ENV)


def test_unlimited_memory_limit_is_rejected(tmp_path):
    from e2e_lib.config import ConfigError, load_config

    path = tmp_path / "e2e.yaml"
    path.write_text(
        DEFAULT_CONFIG.replace("duckdb_memory_limit: 1GB", "duckdb_memory_limit: unlimited"), encoding="utf-8"
    )

    with pytest.raises(ConfigError, match="unlimited"):
        load_config(path, DUMMY_ENV)
