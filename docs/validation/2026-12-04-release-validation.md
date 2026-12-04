# dqdiff release validation

Date: 2026-12-04
Branch: `main`
Commit: `dd2d34c`
Region: `ap-southeast-1` for all AWS and DLF validation

## Current verification

Local gates on the release commit:

| Check | Result |
|---|---|
| Fast suite (Windows, Python 3.12) | **385 passed, 34 skipped, 2 deselected** |
| Fast suite (Windows, Python 3.13, all extras) | **385 passed, 34 skipped, 2 deselected** |
| Ruff, formatting, and `ty` | pass |
| Package build | wheel and sdist built; `twine check` passed |
| Cross-source E2E (default) | **119/119 passed in 436,283 ms**, within the 15-minute target |
| Cross-source E2E (volume) | **133/133 passed in 980,123 ms**; opt-in suite, above the 15-minute default target |

The default benchmark was produced from clean commit `e072418` (pre-rewrite `7022599`) and the volume benchmark from clean commit `eb485ec` (pre-rewrite `14b564c`); both record `git_dirty: false` and no residual resources. The default report is `e2e-benchmark.md`; the volume report is `e2e-benchmark-volume.md`. The report files retain the pre-rewrite hashes because they are unchanged run artifacts.

## History rewrite

The initial push was blocked because commit metadata exposed a private email address. Author and committer emails were rewritten to `5338503+jamshedazhar@users.noreply.github.com`; only the email fields changed, so every commit hash changed. The benchmark artifacts retain the pre-rewrite hashes: `7022599` maps to `e072418` and `14b564c` maps to `eb485ec`.

## Earlier result

The release gates that were previously blocked passed in the earlier validation run. AWS Glue Hive, AWS Glue Iceberg, and DLF Paimon were exercised end-to-end against disposable resources, including clean and one-row mismatch drilldown.

## Earlier evidence

The table below records the earlier release validation run; it predates the E2E harness changes and is retained for the connector, TLS, and scale evidence.

| Check | Result |
|---|---|
| Fast suite (Windows, Python 3.12) | **310 passed, 34 skipped, 2 deselected** |
| Fast suite (Linux container, Python 3.12) | **308 passed, 36 skipped, 2 deselected**; `duck_diff` tests skipped because the extension is not installed in the container |
| Fast suite (Windows, Python 3.13) | **310 passed, 34 skipped, 2 deselected** |
| Real Podman databases | **12 passed:** MySQL 8.4, PostgreSQL 17, SQL Server 2022, Oracle Free 23-slim |
| Live TLS verification | **3 passed:** Postgres `verify-full` with CA, MySQL `verify_identity` with CA, MSSQL rejects an untrusted self-signed certificate |
| DB + TLS combined script | **15 passed** in 119s |
| Real MaxCompute | **1 passed:** clean + mismatch, table dropped |
| AWS Glue Hive | **passed:** created a disposable S3 prefix and Glue table, compared clean/mismatch, deleted both |
| AWS Glue Iceberg | **passed:** created a disposable PyIceberg/Glue table, compared clean/mismatch, deleted table and prefix |
| DLF Paimon | **passed:** disposable table created with a PyPaimon writer helper, compared clean/mismatch with dqdiff's Rust SQLContext on PyArrow 26, then dropped |
| 100M-row scale | **passed:** 20 chunks, clean, 4m25s, no staging left |
| 3,000-table scale | **passed:** clean, ~4m28s shared-connection benchmark |
| Packaging | `uv_build` wheel + sdist, `twine check`, `check-wheel-contents`, `pyroma 10/10` |
| Clean wheel install | CLI, import, `pip check`, connector hints pass |
| Dependency audit | no known vulnerabilities with all extras installed |
| Install size | core ~145 MB; Paimon extra ~417 MB; all runtime extras ~429 MB (no pandas/numpy/DataFusion) |

## Fixes made for release

- Attached DuckDB catalogs now use `catalog.database.table` qualification instead of relying on `USE "<catalog>"`, which does not select Glue/Iceberg catalogs.
- Glue Hive and Glue Iceberg read their schema from the relation Arrow schema, which is required for Iceberg's lazy metadata.
- MySQL and SQL Server keep the catalog `duckdb_columns()` schema path; the Arrow fallback is limited to Glue/Iceberg.
- Paimon uses `SQLContext.sql_stream` so zero-row results retain their Arrow schema.
- Paimon forwards `dlf.oss-endpoint` for public DLF access; Paimon `BYTES` maps to `BLOB`.
- Drilldown views cast columns to the canonical plan types, so `duck_diff` sees identical physical types (for example `TIMESTAMP` vs `TIMESTAMPTZ`).
- `connectors list` now prints `INSTALL <extension>;` for extension-only connectors and pip extras only for SDK connectors.
- Added cross-platform GitHub Actions, a Bash Podman validation script, release metadata, changelog, and security notes.
- Added `ty` type checking with zero errors, Ruff at line length 120, and a 2026-12-01 dependency-resolution cutoff.
- Switched Paimon to the Rust Arrow SQLContext (`pypaimon-rust 0.5.0`); the install profile no longer contains pandas, numpy, polars, pypaimon, or DataFusion. PyArrow is now 26.0.1.
- Switched packaging from setuptools to `uv_build`; the wheel contains code only, while the sdist contains tests, docs, examples, and validation scripts.
- Added live Postgres/MySQL/MSSQL TLS verification tests.
- Lock resolution is capped at `2026-12-01T00:00:00Z`; Python support is `>=3.12,<3.14`.

## Teardown

- AWS Glue databases created by the tests: deleted.
- S3 prefixes created by the tests: deleted.
- DLF databases/tables created by the tests: dropped.
- MaxCompute tables: empty.
- Podman containers and volumes: none.

## Residual risks

- The opt-in 133-case volume suite takes about 16.3 minutes on this host, above the 15-minute target; the 119-case default completes in about 7.3 minutes.
- Public DLF access is in public beta; configure `enable.openapi=true` and `oss_endpoint` as documented.
- Paimon now uses `pypaimon-rust` only; pandas/numpy/fsspec are not installed by any dqdiff extra.
- MSSQL positive TLS trust requires a certificate trusted by the host OS; the live test verifies rejection of the container's self-signed certificate and the explicit trust override.
- MySQL `TIMESTAMP` and SQL Server `DATETIMEOFFSET` canonicalization depends on the remote session timezone; configure those servers to UTC.
- Partition chunking trusts connector partition listings; use a key or `where` for critical tables until the live connector proves exhaustive.
- Exact mode fails closed above 100,000 keys per chunk.
