# dqdiff

![dqdiff social preview](assets/social-preview.png)

Compare schemas and row-level data across AWS Glue Hive/Iceberg, DLF Paimon, MaxCompute, SQL Server, Oracle, PostgreSQL, and MySQL. dqdiff computes fingerprints at the source, compares them in DuckDB, and fetches full rows only for keys that differ.

## Install

```bash
pip install dqdiff
```

Install every connector dependency:

```bash
pip install "dqdiff[all]"
```

Python 3.12 and 3.13 are supported.

## Quick start

Define the connections and tables in a mapping file:

```yaml
connections:
  src:
    type: postgres
    options: {host: pg.example.com, database: sales}
  dst:
    type: mysql
    options: {host: mysql.example.com, database: sales}

tables:
  - name: orders
    source: {connection: src, table: orders}
    destination: {connection: dst, table: orders}
    key: order_id
```

Check the mapping without opening connections:

```bash
dqdiff dry-run --mapping mapping.yaml
```

Run the comparison and write a JSON report:

```bash
dqdiff run --mapping mapping.yaml --state .dqdiff-state.duckdb --report report.json
```

Exit codes are `0` for a clean result, `1` for a mismatch, `2` for a runtime error, and `3` for an invalid mapping or usage error.

## What it handles

- Keyed and keyless tables.
- Filters, column maps, excluded columns, and schema-only checks.
- Range, distinct-value, and partition chunking.
- Resume with the original run ID.
- A configurable DuckDB memory limit and RSS guard.
- Arrow readers from every connector. pandas is not required.

Mismatch drilldown uses the `duck_diff` DuckDB community extension. Install it once:

```sql
INSTALL duck_diff FROM community;
```

## Documentation

- [Architecture](architecture.md)
- [Hash contract](hash-contract.md)
- [CLI](cli.md)
- [Connectors](connectors.md)
- [Scale and memory](scale.md)
- [E2E validation](validation/e2e.md)
- [Releasing](releasing.md)
