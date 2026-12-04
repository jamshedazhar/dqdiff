# Contributing

dqdiff compares data across several engines. Changes to a connector, dialect, or planner path need tests that show the generated behavior, not only a passing happy path.

## Setup

```bash
uv sync --locked --all-extras
```

Python 3.12 is the default interpreter in `.python-version`. To use Python 3.13:

```bash
UV_PYTHON=3.13 uv run pytest -q
```

## Checks

Run these before opening a pull request:

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run ty check
```

For coverage:

```bash
uv run pytest -q --cov=dqdiff --cov-report=term-missing
```

Build the package when changing metadata, dependencies, or packaging:

```bash
uv build
uvx twine check dist/*
```

The docs site uses Zensical:

```bash
uv run zensical serve
uv run zensical build
```

## Tests

Live connector tests are opt-in:

- `@pytest.mark.live`
- `@pytest.mark.real_db`
- `@pytest.mark.real_aws`
- `@pytest.mark.real_aliyun`
- `@pytest.mark.scale`

Do not skip a failing live test to make a local run pass. If the required credentials or services are unavailable, state that the gate was not run.

A connector change needs a unit test for the SQL contract and, when possible, a live test against the target engine. The shared hash fixture in `tests/fixtures/hash_parity.json` is the source of truth for canonical values.

## Conventions

- Keep SQL read-only.
- Return Arrow readers from connectors. Do not load full tables into Python.
- Do not add pandas, numpy, pyiceberg, or the Python pypaimon package.
- Keep text files LF.
- Redact secrets and SQL literals before logging.
- Use Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `chore:`.

## Pull requests

Open a pull request against `main`. Direct pushes to `main` are blocked after branch protection is enabled.

Include:

- The problem and the change.
- Tests that fail before the change and pass after it.
- Any connector or engine limitation that remains.
- A changelog and version update when the change is a release.

All required CI checks must pass. The current matrix covers Windows Python 3.12, Ubuntu Python 3.12, Ubuntu Python 3.13, and packaging.

## Documentation

The docs site is built from `docs/`. Add a page to the `nav` list in `zensical.toml` when it should appear in the sidebar. Generated benchmark reports stay out of the navigation.

## Security

Do not include credentials, account IDs, hostnames, or personal data in issues, pull requests, logs, or test fixtures. Report a vulnerability through the repository's private security advisory.
