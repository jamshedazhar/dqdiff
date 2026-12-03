# Connector onboarding

Each connector is an optional subpackage under `src/dqdiff/connectors/<name>/`, registered through the `dqdiff.connectors` entry point and paired with a dialect under `dqdiff.dialects`. The core package never imports a cloud SDK.

## Matrix

| Connector | Extra | Dialect | Access path | Live-test variable |
|---|---|---|---|---|
| `glue_hive` | `glue` | `duckdb` | DuckDB `glue` catalog | `DQDIFF_GLUE_LIVE` |
| `glue_iceberg` | `iceberg` | `duckdb` | DuckDB `iceberg` with `ENDPOINT_TYPE 'glue'` | `DQDIFF_GLUE_LIVE` |
| `maxcompute` | `maxcompute` | `maxcompute` | PyODPS SQL + Arrow tunnel | `DQDIFF_MAXCOMPUTE_LIVE` |
| `paimon` | `paimon` | `paimon` | PyPaimon DataFusion or DLF `SubmitQuery` | `DQDIFF_PAIMON_LIVE` |
| `mssql` | `mssql` | `tsql` | DuckDB community `mssql` + `mssql_scan` | `DQDIFF_MSSQL_LIVE` |
| `oracle` | `oracle` | `oracle` | `python-oracledb` | `DQDIFF_ORACLE_LIVE` |
| `postgres` | `postgres` | `postgres` | DuckDB `postgres_query` | `DQDIFF_POSTGRES_LIVE` |
| `mysql` | `mysql` | `mysql` | DuckDB `mysql_query` | `DQDIFF_MYSQL_LIVE` |

`dlf_paimon` is accepted as an alias for `paimon`. DuckDB extensions are auto-installed on first `LOAD` unless disabled by the local DuckDB configuration.

## Install

```bash
pip install "dqdiff[glue]"
pip install "dqdiff[iceberg]"
pip install "dqdiff[maxcompute]"
pip install "dqdiff[paimon]"
pip install "dqdiff[mssql]"
pip install "dqdiff[oracle]"
pip install "dqdiff[postgres]"
pip install "dqdiff[mysql]"
pip install "dqdiff[all]"
```

`dqdiff connectors list` prints every connector, its dialect, whether the extension or Python module is present, and the matching install hint.

## Paimon engines

- `query_engine: datafusion` (default) uses PyPaimon's local SQL context. Compared columns are read over the network and hashed locally by DuckDB.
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
- TLS defaults authenticate the server: SQL Server uses `Encrypt=yes` with certificate verification, Postgres uses `sslmode=verify-full`, MySQL uses `ssl_mode=verify_identity`, and Oracle requires a `tcps://` DSN. Override per connection for local, non-TLS test databases (`sslmode: disable`, `ssl_mode: disabled`, `trust_server_certificate: true`, `require_tls: false`).
- Empty results preserve an Arrow schema, so downstream `duck_diff` views remain typed.
- Hash output is lowercase hex and follows the RFC-0001 `hash_version = 2` envelope.

## Live tests

Live tests are skipped unless their variable is set. They issue a single `SELECT 1`-style read and require credentials from the environment; no test writes to a source.
