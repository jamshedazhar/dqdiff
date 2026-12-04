# Command line

The `dqdiff` command reads a YAML mapping and runs one of four commands.

```text
dqdiff dry-run --mapping PATH
dqdiff run --mapping PATH [options]
dqdiff cleanup --state PATH --run-id ID [options]
dqdiff connectors list
```

`dqdiff --version` prints the package version.

## dry-run

```bash
dqdiff dry-run --mapping mapping.yaml
```

The dry run validates the mapping and prints the resolved source and destination relations. It does not open a connection or create a state file.

## run

```bash
dqdiff run --mapping mapping.yaml --state .dqdiff-state.duckdb --report report.json
```

| Option | Default | Purpose |
|---|---|---|
| `--mapping` | required | Mapping file |
| `--state` | `.dqdiff-state.duckdb` | DuckDB state file used for resume |
| `--run-id` | generated | Run identifier used by resume and cleanup |
| `--resume` | false | Resume a previous run. Requires the original `--run-id` |
| `--report` | none | Write the JSON report to this path |
| `--log-queries` | false | Print each connector query with row counts and elapsed time |

Exit codes:

| Code | Meaning |
|---|---|
| `0` | All tables matched |
| `1` | At least one table has a mismatch |
| `2` | Runtime, connector, or cleanup failure |
| `3` | Invalid mapping, configuration, or command usage |

A mismatch report is a successful comparison. Use the report's `status`, `tables`, and per-table counts to decide what to do next.

`--resume` checks the mapping hash and the per-table schema hash. Tables that changed since the original run are compared again from scratch. The original `--run-id` is required.

`--log-queries` uses the connector proxy in `dqdiff.runtime.query_log`. Secrets are redacted, SQL is shortened to a readable prefix, and the log line records the row count and elapsed time.

## cleanup

```bash
dqdiff cleanup --state .dqdiff-state.duckdb --run-id <id> --temp-dir .dqdiff-tmp
```

| Option | Default | Purpose |
|---|---|---|
| `--state` | required | State file from the original run |
| `--run-id` | required | Run identifier to clean |
| `--temp-dir` | `.dqdiff-tmp` | Staging directory to sweep |

Cleanup removes staging data for the run and clears the run's temporary state. It does not delete source or destination tables.

## connectors list

```bash
dqdiff connectors list
```

The command prints each connector type, its status, the DuckDB extension or pip extra it needs, and an install hint. Use it when a mapping fails before the first query.

## Mismatch drilldown

`duck_diff` is a DuckDB community extension. Install it once in the DuckDB environment:

```sql
INSTALL duck_diff FROM community;
LOAD duck_diff;
```

`dqdiff` loads the extension at run time. Clean chunks do not call it. A missing extension fails with an error before any drilldown runs.

## Mapping

A minimal mapping is shown on the [home page](index.md). The full example in `examples/mapping.all.yaml` covers every connector, runtime options, filters, column maps, and chunking.
