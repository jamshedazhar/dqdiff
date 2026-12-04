# dqdiff release validation

Date: 2026-12-04
Branch: `fix/dqdiff-hardening`
Region: `ap-southeast-1` for all AWS and DLF validation

## Result

The release gates that were previously blocked now pass. AWS Glue Hive, AWS Glue Iceberg, and DLF Paimon were exercised end-to-end against disposable resources, including clean and one-row mismatch drilldown.

## Evidence

| Check | Result |
|---|---|
| Fast suite (Windows, Python 3.12) | **310 passed, 34 skipped, 2 deselected** |
| Fast suite (Linux container, Python 3.12) | **308 passed, 36 skipped, 2 deselected**; `duck_diff` tests skipped because the extension is not installed in the container |
| Fast suite (Windows, Python 3.13) | **310 passed, 34 skipped, 2 deselected** |
| Real Podman databases | **12 passed** — MySQL 8.4, PostgreSQL 17, SQL Server 2022, Oracle Free 23-slim |
| Live TLS verification | **3 passed** — Postgres `verify-full` with CA, MySQL `verify_identity` with CA, MSSQL rejects an untrusted self-signed certificate |
| DB + TLS combined script | **15 passed** in 119s |
| Real MaxCompute | **1 passed** — clean + mismatch, table dropped |
| AWS Glue Hive | **passed** — created a disposable S3 prefix and Glue table, compared clean/mismatch, deleted both |
| AWS Glue Iceberg | **passed** — created a disposable PyIceberg/Glue table, compared clean/mismatch, deleted table and prefix |
| DLF Paimon | **passed** — created a disposable database/table in `test_jam`, compared clean/mismatch, dropped database |
| 100M-row scale | **passed** - 20 chunks, clean, 4m25s, no staging left |
| 3,000-table scale | **passed** — clean, ~4m28s shared-connection benchmark |
| Packaging | wheel + sdist build, `twine check`, `check-wheel-contents`, `pyroma 10/10` |
| Clean wheel install | CLI, import, `pip check`, connector hints pass |
| Core dependency audit | no known vulnerabilities in a clean wheel install |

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
- Pinned Paimon 2.x (`pypaimon[sql]>=2.1,<3`); the lock resolves Paimon 2.1.1 and DataFusion 54.1.0.
- Added live Postgres/MySQL/MSSQL TLS verification tests.
- Lock resolution is capped at `2026-12-01T00:00:00Z`; Python support is `>=3.12,<3.14`.

## Teardown

- AWS Glue databases created by the tests: deleted.
- S3 prefixes created by the tests: deleted.
- DLF databases/tables created by the tests: dropped.
- MaxCompute tables: empty.
- Podman containers and volumes: none.

## Residual risks

- Public DLF access is in public beta; configure `enable.openapi=true` and `oss_endpoint` as documented.
- `pypaimon` pins `pyarrow<20` and `fsspec<2026`; the resulting advisories are documented in `SECURITY.md`.
- MSSQL positive TLS trust requires a certificate trusted by the host OS; the live test verifies rejection of the container's self-signed certificate and the explicit trust override.
- MySQL `TIMESTAMP` and SQL Server `DATETIMEOFFSET` canonicalization depends on the remote session timezone; configure those servers to UTC.
- Partition chunking trusts connector partition listings; use a key or `where` for critical tables until the live connector proves exhaustive.
- Exact mode fails closed above 100,000 keys per chunk.
