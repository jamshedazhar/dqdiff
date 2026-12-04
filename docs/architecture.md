# Architecture

dqdiff reads a YAML mapping, opens one connector per configured connection, compares schemas, plans chunks, and runs fingerprint SQL on both sides. DuckDB holds the intermediate keys and hashes. Full compared columns are fetched only for keys that differ.

## Load and validate

`dqdiff run` loads the mapping, resolves secrets, validates connection and table settings, and checks the runtime limits. A dry run stops after printing the resolved source and destination relations.

Each connection is opened once and reused for the whole run. Connectors expose a catalog prefix when they read through an attached DuckDB catalog, so generated SQL can qualify the remote table correctly.

## Schema comparison

The orchestrator reads columns from both connectors, normalizes aliases such as `INT64` to `BIGINT`, applies the table's column map, and compares the logical schemas. The schema status is `compatible`, `warning`, or `incompatible`.

An incompatible table stops before chunk planning and returns no data scan. When `compare.allow_schema_mismatch` is enabled, the run continues with the columns that both sides provide.

## Chunk planning

Range chunking uses the key's minimum and maximum values and splits the range until each chunk is under `runtime.max_rows_per_chunk`. Low-cardinality keys can be split on distinct values instead. Partitioned tables can use connector partition listings.

A composite key recurses on its leading column first. A binary key fails planning instead of generating an unsafe predicate. Keyless tables use one multiset comparison per chunk.

## Fingerprinting

For each chunk, dqdiff runs one query per side that returns `(key, row_hash)`. The key is a length-prefixed canonical envelope. The row hash covers every compared column, in table order, using the rules in [Hash contract](hash-contract.md).

The SQL stays on the source system. DuckDB stores only the returned key and hash columns. Clean chunks usually finish after the aggregate count and checksum comparison.

## Comparison

Tiered mode counts rows and hashes in DuckDB. A key-bound checksum can skip chunks whose fingerprints match. When counts or checksums differ, dqdiff stages the keys and uses the `duck_diff` DuckDB extension for a bounded drilldown.

Drilldown fetches full rows only for keys classified as different. Exact mode fetches every key in the chunk. Keyless mode compares hash multisets and reports counts without attributing differences to keys or columns.

## Connector contract

A connector returns Arrow `RecordBatchReader` objects. It must not materialize a full table in Python. The dialect supplies identifier quoting, canonical value SQL, hashing syntax, and limit syntax.

The source and destination dialects must produce the same UTF-8 canonical values. Any dialect-specific cast belongs in that dialect, not in the orchestrator.

## Memory and staging

`runtime.duckdb_memory_limit` caps DuckDB memory, and `runtime.rss_guard_percent` stops the process when host RSS crosses the configured share of physical memory. Staging is bounded by `runtime.max_temp_bytes`.

Arrow batches pass through the RSS guard. The staging area is encrypted and is removed in `finally`, including on failure.
