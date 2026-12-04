# Security

Report vulnerabilities privately to the maintainer at `jazhar193@gmail.com`; do not open a public issue for an unfixed vulnerability.

## Dependency surface

- Core installs only DuckDB, PyArrow, Pydantic, Typer, PyYAML, and psutil.
- Paimon uses `pypaimon-rust` directly; the install does not include pandas, numpy, polars, fsspec, or the Python `pypaimon` package.
- Glue/Iceberg, SQL Server, PostgreSQL, and MySQL use DuckDB extensions; Oracle and MaxCompute use their optional SDK extras.
- `duck_diff` is a DuckDB community extension and must be installed separately.
