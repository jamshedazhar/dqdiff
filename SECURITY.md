# Security

Report vulnerabilities privately to the maintainer at `jazhar193@gmail.com`; do not open a public issue for an unfixed vulnerability.

## Dependency notes

`pypaimon` currently constrains `pyarrow<20` and `fsspec<2026`. Dependency scanners therefore flag:

- `PYSEC-2026-113` (`pyarrow`): the advisory states that Python bindings are not affected because pre-buffering is not exposed.
- `PYSEC-2026-4217` (`fsspec`): the vulnerable code is `ReferenceFileSystem` template rendering. `dqdiff` does not use `ReferenceFileSystem`; Paimon access uses the DLF REST catalog and table reader.

These are documented exceptions until `pypaimon` relaxes its constraints. Core-only installs and the `[maxcompute]`/`[oracle]` extras do not contain these packages.
