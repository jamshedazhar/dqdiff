# dqdiff

[![CI](https://github.com/jamshedazhar/dqdiff/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jamshedazhar/dqdiff/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dqdiff)](https://pypi.org/project/dqdiff/)
[![Python](https://img.shields.io/pypi/pyversions/dqdiff)](https://pypi.org/project/dqdiff/)
[![License](https://img.shields.io/pypi/l/dqdiff)](https://github.com/jamshedazhar/dqdiff/blob/main/LICENSE)
[![Docs](https://img.shields.io/badge/docs-live-2dd4bf)](https://jamshedazhar.github.io/dqdiff/)

Schema and data parity across AWS Glue (Hive/Iceberg), Alibaba DLF Paimon, MaxCompute, SQL Server, Oracle, Postgres, and MySQL.

`dqdiff` fingerprints rows at the source with a canonical `(key, row_hash)` contract, compares those fingerprints in DuckDB, and uses `duck_diff` only for the small set of keys that differ. Keyless tables compare the multiset of row hashes.

## Install

```bash
uv sync
# or
pip install "dqdiff[all]"
```

The core package has no cloud SDK dependency. Install SDK extras only for connectors that need one:

```bash
pip install "dqdiff[maxcompute]"  # PyODPS
pip install "dqdiff[paimon]"      # Paimon Rust SQLContext + DLF Next SDK
pip install "dqdiff[oracle]"      # python-oracledb
```

Glue Hive/Iceberg, SQL Server, PostgreSQL, and MySQL use DuckDB extensions. DuckDB installs them on first `LOAD`; if extension auto-install is disabled, run the matching `INSTALL <extension>;` command. `dqdiff connectors list` reports the correct action.

All connectors return Arrow `RecordBatchReader` objects. Paimon uses the Rust Arrow SQL context directly, and no dqdiff extra installs pandas or numpy. A core install is about 145 MB; the Paimon extra is about 417 MB; all runtime extras are about 429 MB.

`dqdiff` runs on Windows, Linux, and macOS with Python 3.12 or 3.13.

## Quickstart

```yaml
connections:
  aws:
    type: glue_iceberg
    options: {region: us-east-1, account_id: "123456789012", alias: aws}
  dlf:
    type: dlf_paimon
    options: {region: cn-hangzhou, catalog: sales_lake, endpoint: cn-hangzhou-vpc.dlf.aliyuncs.com}

tables:
  - name: orders
    source: {connection: aws, database: sales, table: orders, where: "dt = '2026-12-01'"}
    destination: {connection: dlf, database: sales, table: orders, where: "dt = '2026-12-01'"}
    key: order_id
    chunk_by: dt
```

For public DLF access use `endpoint: https://dlfnext.<region>.aliyuncs.com` and add `oss_endpoint: oss-<region>.aliyuncs.com`. VPC access uses `<region>-vpc.dlf.aliyuncs.com` and does not need `oss_endpoint`.

```bash
dqdiff dry-run --mapping mapping.yaml
dqdiff run --mapping mapping.yaml --state .dqdiff-state.duckdb
dqdiff run --mapping mapping.yaml --state .dqdiff-state.duckdb --report report.json
dqdiff cleanup --state .dqdiff-state.duckdb --run-id <id> --temp-dir .dqdiff-tmp
```

Requires Python 3.12 or 3.13. Exit codes: `0` clean, `1` mismatch, `2` runtime error, `3` invalid mapping, configuration, or usage error.

`dqdiff run --resume` requires the original `--run-id`. The resume path checks the mapping hash and per-table schema hash; changed tables are re-run from scratch.

### `duck_diff`

Mismatch drill-down uses the `duck_diff` DuckDB community extension. Install it once in the DuckDB extension directory:

```sql
INSTALL duck_diff FROM community;
LOAD duck_diff;
```

`dqdiff` loads the extension at run time and fails with an actionable error if it is missing. Clean chunks never call `duck_diff`; tiered mode stages only `(key, row_hash)` first.

## Guarantees and limits

- Staging uses DuckDB encrypted Parquet under `runtime.temp_dir`; DuckDB spill is encrypted. The per-run key is discarded, and staging is deleted per chunk and at run end. Only aggregate summaries remain in the state store.
- DuckDB memory defaults to 40% of RAM (hard cap 50%) with a 70% RSS watchdog. A chunk that exceeds the budget fails rather than silently swapping or OOMing.
- Runs compare current data, not a point-in-time snapshot. Resume reuses completed chunks when the config hash is unchanged; data that changed during the run is not detected.
- Glue Hive/Iceberg fingerprints are computed by DuckDB while scanning S3. For very large tables, use `where` and `chunk_by` to bound egress.
- Keyless mode reports missing/extra row hashes and counts; it cannot attribute changes to columns or print keys.
- Complex types (arrays, maps, structs) are rejected in v1. Oracle empty strings are NULL; SQL Server `ROW_VERSION` is treated as `BIGINT`.

## Validation

Live tests cover MySQL, PostgreSQL, SQL Server, Oracle, MaxCompute, AWS Glue Hive/Iceberg, and DLF Paimon, including TLS server verification. The 100M-row and 3,000-table scale checks pass locally. See `docs/validation/2026-12-04-release-validation.md` for the latest evidence and residual risks. The cross-source E2E harness is documented in `docs/validation/e2e.md`; its default benchmark runs 119 non-volume cases across all seven pairs with four workers and targets a 15-minute wall clock, while `--volume` adds the two volume cases.

## Documentation

- Documentation site: https://jamshedazhar.github.io/dqdiff/
- Architecture: `docs/architecture.md`
- Hash contract: `docs/hash-contract.md`
- CLI: `docs/cli.md`
- Connector matrix: `docs/connectors.md`
- Scale validation: `docs/scale.md`
- Release validation: `docs/validation/2026-12-04-release-validation.md`
- E2E validation: `docs/validation/e2e.md`
- E2E benchmark: `docs/validation/e2e-benchmark.md`
- Releasing: `docs/releasing.md`

The Zensical site builds with `uv run zensical build` and previews with `uv run zensical serve`.

## Development

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run ty check
```

Live tests are opt-in with `@pytest.mark.live`; scale tests are opt-in with `@pytest.mark.scale`.

## License

Apache License 2.0. See `LICENSE`.
