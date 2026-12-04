# Changelog

## 0.1.0 - 2026-12-04

Initial release.

- Compare schema and data across AWS Glue Hive/Iceberg, Alibaba DLF Paimon,
  MaxCompute, SQL Server, Oracle, PostgreSQL, and MySQL.
- Canonical row hashing with a server-side `(key, row_hash)` contract.
- Tiered comparison in DuckDB with bounded `duck_diff` drilldown.
- Keyless comparisons, filtered/scoped mappings, resume, encrypted staging.
- Cross-platform CLI for Windows, Linux, and macOS on Python 3.12–3.13.
- Live validation against MySQL, PostgreSQL, SQL Server, Oracle, MaxCompute,
  AWS Glue Hive/Iceberg, and DLF Paimon, including TLS server verification.
- Paimon 2.x support with `pypaimon[sql]>=2.1`.
