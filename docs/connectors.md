# Connector onboarding

Each connector is an optional subpackage under `src/dqdiff/connectors/<name>/`, registered through the `dqdiff.connectors` entry point and paired with a dialect under `dqdiff.dialects`. The core package never imports a cloud SDK.

## Matrix

| Connector | Extra | Dialect | Access path | Live-test variable |
|---|---|---|---|---|
| `glue_hive` | DuckDB `INSTALL glue;` | `duckdb` | DuckDB `glue` catalog | `DQDIFF_REAL_AWS` |
| `glue_iceberg` | DuckDB `INSTALL iceberg;` | `duckdb` | DuckDB `iceberg` with `ENDPOINT_TYPE 'glue'` | `DQDIFF_REAL_AWS` |
| `maxcompute` | `maxcompute` | `maxcompute` | PyODPS SQL + Arrow tunnel | `DQDIFF_MAXCOMPUTE_LIVE` |
| `paimon` | `paimon` | `paimon` | Paimon Rust SQLContext or DLF `SubmitQuery` | `DQDIFF_REAL_ALIYUN` |
| `mssql` | DuckDB `INSTALL mssql;` | `tsql` | DuckDB community `mssql` + `mssql_scan` | `DQDIFF_MSSQL_LIVE` |
| `oracle` | `oracle` | `oracle` | `python-oracledb` | `DQDIFF_ORACLE_LIVE` |
| `postgres` | DuckDB `INSTALL postgres;` | `postgres` | DuckDB `postgres_query` | `DQDIFF_POSTGRES_LIVE` |
| `mysql` | DuckDB `INSTALL mysql;` | `mysql` | DuckDB `mysql_query` | `DQDIFF_MYSQL_LIVE` |

`dlf_paimon` is accepted as an alias for `paimon`. DuckDB extensions are auto-installed on first `LOAD` unless disabled by the local DuckDB configuration.

## Install

```bash
pip install "dqdiff[maxcompute]"
pip install "dqdiff[paimon]"
pip install "dqdiff[oracle]"
pip install "dqdiff[all]"
```

DuckDB extensions are installed by DuckDB on first `LOAD`. In environments where auto-install is disabled, run `INSTALL glue;`, `INSTALL iceberg;`, `INSTALL mssql;`, `INSTALL postgres;`, or `INSTALL mysql;`. `dqdiff connectors list` prints every connector, its dialect, whether the extension or Python module is present, and the matching `INSTALL` or `pip install` hint.

For public DLF Paimon access, set `endpoint: https://dlfnext.<region>.aliyuncs.com` and `oss_endpoint: oss-<region>.aliyuncs.com`. The public endpoint requires `enable.openapi=true` on the DLF catalog.

## Paimon engines

- `query_engine: datafusion` (default) uses the Paimon Rust SQL context directly. Compared columns are read over the network as Arrow batches and hashed locally by DuckDB; no pandas or numpy dependency is installed.
- `query_engine: submit_query` uses the DLF Next OpenAPI `SubmitQuery`/`GetQuery` pair and reads the returned Arrow/Parquet download URL. It is bounded by `submit_query_limit` (default `10000`) and fails rather than truncating silently.

## Onboarding checklist

1. Implement `Connector`: `connect`, `close`, `get_columns`, `list_partitions`, `estimate_rows`, `execute_arrow`, `scan_by_keys`.
2. Implement `Dialect`: quoting, canonical cast, hash, concat, row hash, key expression, segment checksum.
3. Import optional SDKs inside `connect()`; never at module import time.
4. Register the connector class and dialect class in `pyproject.toml`.
5. Add unit tests with mocks plus an opt-in `@pytest.mark.live` smoke test.
6. Run the connector contract tests and `uv run ruff check .`.

## Rules

- `execute_arrow(sql)` returns an incremental Arrow `RecordBatchReader`; it must not call `read_all()` on the whole result.
- `scan_by_keys` accepts raw key columns, not the canonical `__key`. Large key sets are batched at `key_batch_size` (default `1000`) rather than one unbounded `IN` list.
- A missing SDK or DuckDB extension raises `ConnectorNotInstalledError` with the exact `INSTALL`/`pip install "dqdiff[<extra>]"` hint.
- No connector may modify `engine/`, `queries/`, `planner/`, or `state/`.
- `ROW_VERSION`/SQL Server `TIMESTAMP` is cast to `BIGINT`; `DATETIME2` is a datetime and is not affected. Oracle `NUMBER(p,0)` above 18 digits maps to `DECIMAL(p,0)`, not `BIGINT`, and LOB objects are fetched as bytes/strings.
- Oracle identifiers are uppercase by default (`sales.orders` resolves as `SALES`.`ORDERS`); column aliases stay lowercase so mixed-engine mappings match.
- TLS defaults authenticate the server: SQL Server uses `Encrypt=yes` with certificate verification, Postgres uses `sslmode=verify-full`, MySQL uses `ssl_mode=verify_identity`, and Oracle requires a `tcps://` DSN. Postgres accepts `sslrootcert`, `sslcert`, and `sslkey`; MySQL accepts `ssl_ca`, `ssl_cert`, and `ssl_key`. Override per connection for local, non-TLS test databases (`sslmode: disable`, `ssl_mode: disabled`, `trust_server_certificate: true`, `require_tls: false`).
- Empty results preserve an Arrow schema, so downstream `duck_diff` views remain typed.
- Hash output is lowercase hex and follows the RFC-0001 `hash_version = 2` envelope.

## Live tests

Live tests are skipped unless their variable is set. They require credentials from the environment; no test writes to a production source.

```bash
# AWS Glue Hive + Iceberg (creates and drops a Glue database/table and S3 prefix)
DQDIFF_REAL_AWS=1 \
DQDIFF_GLUE_BUCKET=dqdiff-validation-bucket \
DQDIFF_GLUE_ACCOUNT_ID=123456789012 \
DQDIFF_GLUE_REGION=ap-southeast-1 \
uv run pytest tests/integration/test_real_glue.py -q -m real_aws

# DLF Paimon (creates and drops a database/table in the configured catalog)
DQDIFF_REAL_ALIYUN=1 \
DQDIFF_PAIMON_CATALOG=example_catalog \
DQDIFF_PAIMON_REGION=ap-southeast-1 \
DQDIFF_PAIMON_ENDPOINT=https://dlfnext.ap-southeast-1.aliyuncs.com \
DQDIFF_PAIMON_OSS_ENDPOINT=oss-ap-southeast-1.aliyuncs.com \
uv run pytest tests/integration/test_real_paimon.py -q -m real_aliyun
```

The Paimon live test uses PyPaimon only to create its disposable table; the runtime connector uses `pypaimon-rust`. Install `pypaimon==2.1.1` separately if you want to run that setup path.
