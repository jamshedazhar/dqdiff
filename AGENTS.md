# AGENTS.md

This file tells coding agents how to work in the dqdiff repository. Read it before changing code, tests, or validation artifacts.

## Project

dqdiff compares schemas and row-level data across AWS Glue Hive/Iceberg, DLF Paimon, MaxCompute, SQL Server, Oracle, PostgreSQL, and MySQL. It fingerprints rows at the source, compares them in DuckDB, and uses `duck_diff` for drilldown. Connectors return Arrow `RecordBatchReader` objects. Pandas, NumPy, PyIceberg, and the Python Paimon writer are not part of the runtime.

Python 3.12 is the default interpreter in `.python-version`. CI also runs Python 3.13.

## Setup

```bash
uv sync --locked --all-extras
```

Run project commands through `uv run`. To use Python 3.13 locally:

```bash
UV_PYTHON=3.13 uv run pytest -q
```

## Checks

Run these before committing:

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run ty check
```

Package checks:

```bash
uv build
uvx twine check dist/*
```

Docs checks:

```bash
uv run zensical build
```

Live tests use `@pytest.mark.live`, `real_db`, `real_aws`, `real_aliyun`, or `scale`. Do not weaken or skip a failing live test to make a local run pass. If credentials are unavailable, report the gate as unrun.

## Layout

- `src/dqdiff/connectors/`: connectors and dialects for each engine.
- `src/dqdiff/planner/`: chunk planning and distinct-value selection.
- `src/dqdiff/queries/`: SQL generation and predicate handling.
- `src/dqdiff/engine/`: orchestration, fingerprints, and drilldown.
- `src/dqdiff/runtime/`: DuckDB session, staging, memory guard, and query logging.
- `src/dqdiff/security/`: SQL validation and redaction.
- `scripts/validation/`: the E2E harness.
- `tests/`: unit, connector, and integration tests.
- `docs/`: operator and validation documentation.

## Connector rules

- Return Arrow readers. Do not materialize full tables in Python.
- Keep SQL read-only. Use the existing `Dialect` and `Connector` contracts.
- Match the canonical hash contract: type-tagged UTF-8 values, fixed column order, lowercase hex.
- MSSQL hashes must convert to UTF-8 `VARCHAR` before `HASHBYTES`.
- MaxCompute timestamps use millisecond `DATETIME`; E2E timestamps are truncated to milliseconds.
- Add a test for every connector, dialect, or planner change.

## Validation harness

The default E2E profile runs 119 cases across seven pairs with four workers and targets 15 minutes. `--volume` adds the two volume cases for 133 runs.

```powershell
$env:DQDIFF_GLUE_BUCKET = "..."
$env:DQDIFF_PAIMON_CATALOG = "..."
$env:DQDIFF_MAXCOMPUTE_PROJECT = "..."
uv run --extra all python scripts/validation/e2e.py --config scripts/validation/e2e_config.yaml
```

Write a volume run to a separate report:

```powershell
uv run --extra all python scripts/validation/e2e.py --config scripts/validation/e2e_config.yaml --volume --benchmark docs/validation/e2e-benchmark-volume.md
```

The harness writes Markdown and a sibling JSON file. Treat both as generated artifacts. Do not hand-edit benchmark results.

## Safety

- Never commit credentials, account IDs, hostnames, or personal data.
- Redact SQL and errors with `redact_sql` or `redact_text` before logging.
- Keep generated mappings and logs out of git. `.dqdiff-e2e/` is ignored.
- All text files use LF.
- Do not add `pandas`, `numpy`, `pyiceberg`, or the Python `pypaimon` package.

## Git

- Use Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `chore:`.
- Commit author and committer email is `5338503+jamshedazhar@users.noreply.github.com`.
- Run the full checks before pushing.
- Open a pull request for changes.
- Do not force-push or rewrite shared history without explicit approval.
- CI must pass on Windows, Linux 3.12/3.13, and the package job.

## Release

Keep the version in `pyproject.toml` and `src/dqdiff/__init__.py` equal and update `CHANGELOG.md`. A push to `main` creates the matching `v<version>` tag when it does not exist and dispatches `release.yml`. That workflow checks the tag against the package version, builds the distribution, and publishes to PyPI through trusted publishing with the `pypi` environment. A push with an existing version tag reuses the tag and does not publish again. No PyPI token is stored in the repository.

## Versioning

The current version is `0.1.0` and the package is Beta. Patch releases fix existing behavior. Minor releases add features or change configuration, reports, hashing, or connector behavior.
