# dqdiff hardening validation report

Date: 2026-12-04
Branch: `fix/dqdiff-hardening`
Base: `855dd86` (`main`: spec/plan/ADR/RFC)

## Result

The hardening plan is complete except for the AWS Glue and DLF Paimon live checks, which are blocked by the environment. No failure was suppressed or reported as a pass.

- Fast suite: `uv run pytest -q` -> **300 passed, 28 skipped, 2 deselected**.
- Lint/format: `uv run ruff check .` and `uv run ruff format --check .` -> clean.
- Real `duck_diff` extension: default mismatch summary and bounded drilldown pass (`tests/test_duckdiff_integration.py`, `tests/test_bounded_drilldown.py`).
- Real Podman databases: **12 passed** against MySQL 8.4, PostgreSQL 17, SQL Server 2022, and Oracle Free 23-slim (final run 77.6 s).
- Real MaxCompute: **1 passed** against the existing `test_jam` project; disposable table created and dropped.
- Scale: 10M-row chunked/clean test passed in ~25 s; 100M opt-in not run.
- Packaging: wheel and sdist built successfully.

## Real database validation

`scripts/validation/podman.ps1` removes stale containers, starts one database at a time, runs `tests/integration/test_real_databases.py -m real_db`, and removes containers/volumes in `finally`.

Coverage per database:

- Clean run against a matching DuckDB table.
- One-row mismatch with drilldown.
- Duplicate-key detection.
- Typed values: Unicode text (MySQL/Postgres), `NULL`, decimal trailing zeros, negative decimals, microsecond timestamps, binary values, and DOUBLE values (`0.1`, `-0.5`, `1e20`).

The final script run passed all 12 tests. Teardown check:

```text
podman ps -a        -> no containers
podman volume ls    -> no volumes
```

Bugs found and fixed during this validation:

- MySQL/Postgres/MSSQL connectors advertised the `duckdb` dialect, so DuckDB SQL was sent to the remote engine. They now declare `mysql`, `postgres`, and `tsql`.
- Oracle identifiers: logical names are lowercase, physical names are uppercase, table names are upper-cased, and table aliases are quoted. Quoted mixed-case objects must use `query` mode.
- Oracle `DATETIME`/`NUMBER`/LOB handling: `fetch_decimals`, `fetch_lobs=False`, `NUMBER(p,0)` above 18 digits maps to `DECIMAL(p,0)`, LOBs are bytes/strings, and empty results keep Arrow types.
- Oracle decimal formatting now emits a leading zero for values below 1 (`-0.5000`, not `-.5000`).
- Oracle no longer uses `LIMIT` or unquoted `__` identifiers; it uses `FETCH FIRST` and quoted aliases.
- MSSQL `DATETIME2` was incorrectly mapped to `BIGINT` because it surfaces as `TIMESTAMP`; only `ROWVERSION` maps to `BIGINT`. `MSSQL_` type prefixes are normalized.
- MSSQL `FORMAT` returns `NVARCHAR`; timestamps/floats are now converted to UTF-8 `VARCHAR` before `HASHBYTES`, so they hash as UTF-8 rather than UTF-16.
- MSSQL `CONCAT` with one compared column is avoided.
- MaxCompute/Paimon/Oracle/MySQL ``IN`` scans are batched; empty MaxCompute results keep a typed Arrow schema.
- MaxCompute DATETIME and TIMESTAMP use the correct `TO_CHAR` overload, decimals use `FORMAT_NUMBER` with commas removed, and PyODPS timezone conversion is disabled to keep UTC canonical values stable.
- SQL validation now rejects backslash escape ambiguity and dangerous read-only-looking functions (`dblink_exec`, `pg_read_file`, `read_text`, `utl_http`, `OPENROWSET`, and similar).
- Schema-only runs report `schema_mismatch` when types/columns differ; drilldown that finds only tolerance-equal rows now clears the fingerprint mismatch; resume invalidates stale chunk plans.
- Binary chunk keys fail closed. Null-key drilldown is supported for local joins and generated as `IS NULL` predicates for remote key scans.
- TLS now verifies servers by default: Postgres `verify-full`, MySQL `verify_identity`, SQL Server certificate verification on, and Oracle requires a `tcps://` DSN. Local-disposable tests explicitly disable verification.
- Planner min/max, distinct-value, and bounded-count queries now apply the table `where` filter.
- State chunk inserts use an explicit column list so old state databases migrate safely.

## MaxCompute validation

Project: `test_jam` (pre-existing; no project was created). Table `dqdiff_validation_<timestamp>` was created with BIGINT, STRING, DECIMAL(18,4), DOUBLE, DATETIME, and BINARY columns, populated with three rows, compared against DuckDB:

- clean run: `clean`, `identical=3`;
- one-row changed decimal: `mismatch`, `different=1`;
- table dropped in `finally`; `list_tables()` is empty afterwards.

## Residual risks

- MySQL `TIMESTAMP` and SQL Server `DATETIMEOFFSET` canonicalization still depends on the remote session timezone. The live fixtures use DATETIME/DATETIME2 without offsets; configure those servers to UTC for cross-zone comparisons.
- Quoted mixed-case Oracle objects require `query` mode; table identifiers are upper-cased.
- DLF Paimon and AWS Glue are not live-validated in this environment.
- Binary keys fail closed during planning; use a text key or `single_chunk`.
- Partition chunking trusts `list_partitions()`. NULL partition values get their own chunk, but a connector that omits non-NULL partition values could still leave rows unscanned; use a key or `where` for critical tables until the live connector proves exhaustive partition listing.
- Exact mode is capped at 100,000 keys per chunk and fails closed above that cap.

## Blocked validations

### AWS Glue

No AWS CLI and no AWS credentials are available in this environment. The Glue attach/dialect code is covered by unit and DuckDB-catalog tests, but no live AWS Glue check was possible.

### DLF Paimon

`aliyun dlfnext ListCatalogs --region ap-southeast-1` returns:

```json
{"catalogs":[],"nextPageToken":null,"prepayResource":[]}
```

The catalog referenced by the earlier plan (`clg-paimon-...`/`dlf_dev`) has been deleted. Creating a disposable catalog is denied:

```text
403: User acs:ram::5325465524495559:user/testuser doesn't have privilege
CREATECATALOG on CATALOG *
```

`aliyun maxcompute ListQuotas` is also denied (`NO_PERMISSION`), but an existing MaxCompute project was available and used for the successful validation above.

## Hash and runtime contract

- `hash_version = 2`.
- Per-column envelope: `V|<tag>|<value>` or `N|<tag>`.
- Floats: 15 significant digits in normalized scientific notation; verified equal for DuckDB, Postgres, MySQL, MSSQL, Oracle, and MaxCompute on real values (`0.1`, `-0.5`, `1e20`).
- Decimals: aligned to the maximum scale across both sides.
- Timestamps: UTC, microsecond formatting; connector sessions use `TimeZone='UTC'` (Oracle also sets `TIME_ZONE` and `NLS_NUMERIC_CHARACTERS`).
- Binary: uppercase hex.
- Key values: length-prefixed with explicit NULL markers.
- Streaming: connectors return Arrow `RecordBatchReader`s; staging and drilldown are guarded per batch; different-key drilldown is capped at 100,000 keys per chunk and batched at 50,000.
- Staging writes are budgeted, cleanup failures raise, and orphan run directories are swept at run start.

## Commits

- `80c3929` canonical `ComparisonPlan`
- `d221877` read-only SQL, safe literals, safe paths
- `fe92297` secrets, redaction, sanitized errors
- `67b0b5c` resume/schema hash/aggregates
- `53c9295` NULL keys, duplicate segments, drilldown counts
- `9adcc16` type-aware chunk planning
- `5846f8c` query-mode connectors
- `6f4fc78` canonical type rendering and dialect parity
- `ff3eee1` real `duck_diff` defaults and bounded drilldown
- `4ea3edd` streaming, budgets, cleanup, connection reuse
- `3985057` connector correctness and lifecycle
- `cffe943` CLI/report/packaging/docs
- `08710ef` real Podman database validation
- `31e7153` Aliyun harness and blockers
- `58de769` float parity on real databases
- `33e0f48` MaxCompute validation and connector lifecycle
- `9594cfe` validation/teardown report
- `5c4e66c` connector cleanup on failed setup
- `9c98871` adversarial review gap fixes
- `1405b0b` query/TLS/keyless hardening
