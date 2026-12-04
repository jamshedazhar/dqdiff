# Scale and hash-parity validation

## Chunk sizing

`runtime.max_rows_per_chunk` bounds the rows a source may return for one fingerprint query. The planner splits by the key range (or `chunk_by`) and applies the same logical predicate to both sides with each side's physical column names.

- Rows per chunk: `max_rows_per_chunk` (default `2,000,000`).
- Segment pre-pass: each chunk computes `count(*)` and a key-bound checksum. Equal checksums skip the key+hash transfer entirely.
- Drill-down is bounded: only keys classified as `different` are fetched, in batches of `50,000`, and each batch is staged, compared, and deleted. At most `100,000` different keys are retained per chunk for drill-down; aggregate mismatch counts remain exact when that cap is reached.
- `exact` mode drills down every key in the chunk, including chunks whose hashes match.
- Keyless mode never calls `duck_diff`; it compares hash multisets per chunk.

## Memory and disk

- `runtime.duckdb_memory_limit` default `40%` of physical RAM; keep it at or below `50%`.
- `runtime.rss_guard_percent` default `70`; the watchdog aborts a chunk before the process exceeds it.
- `runtime.max_temp_bytes` default `50GB`; DuckDB spill is capped and encrypted with `temp_file_encryption=true`.
- Staging uses encrypted Parquet under `temp_dir/staging/<run_id>`. Each chunk deletes its staging file; the run deletes the run directory. The per-run Parquet key is discarded, so crash leftovers are unreadable. Staging writes are counted against `max_temp_bytes`, and the report records total staged bytes.
- Orphan staging directories from crashed runs are removed when the next run starts. Cleanup failures raise instead of being ignored.
- A single SQL round trip carries only `(canonical key, row_hash)` for clean chunks. Full compared columns are fetched only for `different` keys.
- One connector instance is reused per configured connection for the whole run; each connector returns incremental Arrow batches and the RSS guard runs per batch.
- The JSON report records the hash function/version, time window, duration, staged bytes, per-table schema status, row counts, and mismatch counts.

## Running the tests

```bash
# Fast suite, no large tables
uv run pytest -q -m "not scale"

# 10M-row clean run with segment pre-pass
uv run pytest tests/test_scale.py -q -m scale

# 100M-row opt-in run
DQDIFF_SCALE_100M=1 uv run pytest tests/test_scale.py::test_100m_rows_opt_in -q -m scale
```

The 10M test asserts ten chunks, a clean report, segment-prepass execution, a configured memory limit, and no staging data left behind. The 100M test additionally requires the environment opt-in and asserts twenty chunks.

## Measured baseline

On the development laptop (Windows, DuckDB 2.0.1, 4 threads, 1GB DuckDB limit):

| Test | Rows | Chunks | Time |
|---|---:|---:|---:|
| `test_100k_rows_chunked_and_cleaned` | 100,000 | 4 | ~1s |
| `test_10m_rows_chunked_with_segment_prepass` | 10,000,000 | 10 | ~23s |
| `test_100m_rows_opt_in` | 100,000,000 | 20 | ~4m25s |

A separate 3,000-table synthetic run completed clean in ~4m28s using a shared-connection fixture.

These are synthetic local tables; network egress, cloud SQL latency, and connector SDK overhead are not included. Run the live connector tests before trusting a production mapping.

## Hash parity

`tests/fixtures/hash_parity.json` covers NULL vs empty string, trailing spaces, Unicode, decimal scale, microsecond timestamps, negative zero, binary values, float precision/range, type-tag collisions, and a 50-column wide row. `tests/test_hash_parity.py` checks each case against the independent Python reference in `tests/hash_reference.py` through DuckDB. Floats use 15 significant digits in normalized scientific notation, which masks binary noise while preserving meaningful differences; DuckDB, Postgres, and MySQL were checked against the same values.

The other dialects are validated by template contract tests (type tags, NULL envelope, canonical casts, MD5 call shape) and by opt-in live parity tests. Cross-engine parity is not proven until those live tests run against the same fixture on every engine.
