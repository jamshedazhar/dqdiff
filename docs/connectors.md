# Connector onboarding

Each connector is an optional subpackage under `src/dqdiff/connectors/<name>/`, registered through the `dqdiff.connectors` entry point and paired with a dialect under `dqdiff.dialects`.

## Checklist

1. Implement `Connector`: `connect`, `close`, `get_columns`, `list_partitions`, `estimate_rows`, `execute_arrow`, `scan_by_keys`.
2. Implement `Dialect`: quoting, canonical cast, hash, concat, row hash, key expression, segment checksum.
3. Import optional SDKs inside `connect()`; never at module import time.
4. Register the connector class and dialect class in `pyproject.toml`.
5. Add unit tests with mocks plus an opt-in `@pytest.mark.live` smoke test.
6. Run the connector contract tests and `uv run ruff check .`.

## Rules

- `execute_arrow(sql)` executes SQL in the connector's declared dialect.
- `scan_by_keys` accepts raw key columns, not the canonical `__key`.
- A missing SDK raises `ConnectorNotInstalledError` with `pip install "dqdiff[<extra>]"`.
- No connector may modify `engine/`, `queries/`, `planner/`, or `state/`.
- `ROW_VERSION` is cast to `BIGINT` for MSSQL. Oracle empty strings are NULL.
- Hash output is lowercase hex and follows the RFC-0001 envelope.
