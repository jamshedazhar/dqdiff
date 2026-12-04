# Cross-source E2E validation

The E2E harness validates the seven requested `dqdiff` source→destination pairs with public data at light and complex scale. It seeds Glue Hive, Glue Iceberg, DLF Paimon, MaxCompute, and a disposable MSSQL container, runs every selected case concurrently, proves the DuckDB memory limit was active, tears down the resources, and writes a benchmark report plus a separate machine-readable JSON file. The default benchmark is 119 non-volume cases (17 per pair), uses four workers, and targets a 15-minute wall clock. `--volume` adds the two volume cases for 133 runs.

Pairs:

- Glue Hive → DLF Paimon
- Glue Hive → MaxCompute
- Glue Iceberg → DLF Paimon
- Glue Iceberg → MaxCompute
- MSSQL → Glue Hive
- MSSQL → Glue Iceberg
- MSSQL → DLF Paimon

## Prerequisites

- Python 3.12 or 3.13 and `uv`.
- Podman or Docker for the disposable MSSQL container.
- AWS credentials with Glue and S3 access, and an existing S3 bucket for Parquet and Iceberg data.
- Aliyun credentials with DLF and MaxCompute access.
- An existing DLF Paimon catalog.
- A MaxCompute V2.0 project (required for `TINYINT`, `SMALLINT`, `INT`, `BOOLEAN`, `DATE`, `BINARY`, and `DATETIME`). The harness runs a one-row type preflight and fails before seeding if the project is not V2.0.
- The MSSQL image is pulled on first use by Podman or Docker.

The harness does not create the S3 bucket, DLF catalog, or MaxCompute project. It creates and drops only resources whose names contain its run id.

## Environment

Required:

```powershell
$env:DQDIFF_GLUE_BUCKET = "my-validation-bucket"
$env:DQDIFF_PAIMON_CATALOG = "my-paimon-catalog"
$env:DQDIFF_MAXCOMPUTE_PROJECT = "my-maxcompute-project"
```

Optional:

```powershell
$env:DQDIFF_GLUE_ACCOUNT_ID = "123456789012"   # resolved with STS when omitted
$env:DQDIFF_GLUE_REGION = "ap-southeast-1"
$env:DQDIFF_PAIMON_REGION = "ap-southeast-1"
$env:DQDIFF_PAIMON_ENDPOINT = "https://dlfnext.ap-southeast-1.aliyuncs.com"
$env:DQDIFF_PAIMON_OSS_ENDPOINT = "oss-ap-southeast-1.aliyuncs.com"
$env:DQDIFF_MAXCOMPUTE_ENDPOINT = "https://service.ap-southeast-1.maxcompute.aliyun.com/api"
$env:DQDIFF_MSSQL_PASSWORD = "use-a-strong-password"  # generated per run when omitted
```

AWS credentials come from the normal boto3 chain (environment, profile, or SSO). Aliyun credentials come from `ALIBABA_CLOUD_ACCESS_KEY_ID`/`ALIBABA_CLOUD_ACCESS_KEY_SECRET` or `~/.aliyun/config.json`. Secrets are passed to `dqdiff` child processes as environment variables and are never written to generated mappings, logs, or the benchmark.

## One command

```powershell
uv run --extra all python scripts/validation/e2e.py --config scripts/validation/e2e_config.yaml
```

The command validates all datasets and all seven pairs, runs 119 non-volume cases by default, writes the benchmark report and JSON, prints its path, and exits with the status described below.

## Filters

```powershell
# One public dataset family; edge cases are always included
uv run --extra all python scripts/validation/e2e.py --config scripts/validation/e2e_config.yaml --dataset tpch

# A subset of pairs or cases
uv run --extra all python scripts/validation/e2e.py --config scripts/validation/e2e_config.yaml --pair hive_to_paimon,mssql_to_hive --case orders_clean,trips_clean

# Include the two volume cases (133 runs)
uv run --extra all python scripts/validation/e2e.py --config scripts/validation/e2e_config.yaml --volume

# Raise concurrency above the default of four
uv run --extra all python scripts/validation/e2e.py --config scripts/validation/e2e_config.yaml --workers 6

# Compatibility alias; volume is off by default
uv run --extra all python scripts/validation/e2e.py --config scripts/validation/e2e_config.yaml --quick

# Expand and write mappings without touching AWS, Aliyun, or a container
uv run --extra all python scripts/validation/e2e.py --config scripts/validation/e2e_config.yaml --plan --dataset tpch --quick

# Keep resources for debugging; the benchmark records that they remain
uv run --extra all python scripts/validation/e2e.py --config scripts/validation/e2e_config.yaml --keep
```

`--dataset` accepts `tpch`, `tpcds`, `tlc`, `edge`, or `all`/`both` (default). Volume is off by default; `--volume` adds `lineitem_volume` and `trips_volume` for 133 runs. `--quick` is accepted for compatibility and leaves volume off. `--workers N` overrides the configured concurrency, and `--quick` plus `--volume` is rejected.

## Output

Default benchmark files:

```
docs/validation/e2e-benchmark.md
docs/validation/e2e-benchmark.json
```

The Markdown report contains the header, preflight, seeding, scenario results, memory proof, coverage, cleanup, and totals, and links to the JSON file. The header records the git commit and whether the working tree was dirty. The JSON file contains the complete machine-readable data, including every run and seed record. The totals record the worker count, wall clock, target minutes, and whether the run met the target. Override the report path with `--benchmark PATH`; the JSON file uses the same stem with `.json`. For a volume release run, use `--benchmark docs/validation/e2e-benchmark-volume.md` to keep it beside the default report.

## Console output

The harness prints live progress:

```
[seed 3/44] glue_hive/e2e_tpch_orders ok rows=1500 duration_ms=340
[12/119] hive_to_paimon orders_clean start
[hive_to_paimon/orders_clean] [query] aws_hive start sql=SELECT ...
[hive_to_paimon/orders_clean] [query] aws_hive done rows=1500 elapsed_ms=420
[12/119] hive_to_paimon orders_clean pass duration_ms=2100
```

Each source/destination query logs its start, elapsed time, and row count. Long SQL is shortened to a readable prefix, and credential values are redacted. The progress lines are also written to the per-case log under `.dqdiff-e2e/runs/<run_id>/logs/`, with quoted values replaced by `'***'`. Direct `dqdiff run` calls can enable query logging with `--log-queries`.

Per-run artifacts, generated mappings, state stores, JSON reports, logs, and the TLC cache live under:

```
.dqdiff-e2e/
  cache/
  runs/<run_id>/mappings/
  runs/<run_id>/reports/
  runs/<run_id>/logs/
  runs/<run_id>/state/
  tmp/
```

The directory is git-ignored. Generated mappings contain no secret values.

## Exit codes

| Code | Meaning | What to do |
|---|---|---|
| 0 | All expected results and cleanup passed | None |
| 1 | One or more scenario expectations or counts failed | Inspect the scenario table and per-run JSON reports |
| 2 | Setup, runtime, or cleanup failure | Inspect the preflight/seed/cleanup sections and logs |
| 3 | Invalid config, credentials, or usage | Fix the named missing variable or argument |

The expected `types_schema` case exits 2 inside `dqdiff` (incompatible schema) and is recorded as a pass. Any other child exit 2 or 3 is a harness runtime/config failure.

## Teardown

Cleanup runs in `finally` even after a seed, run, or assertion failure. It drops Glue Iceberg and Hive tables/databases, the Paimon database, MaxCompute tables, the MSSQL container, and the run's S3 prefix. Hive and Iceberg use separate databases, so one teardown cannot delete the other's tables. Cleanup actions are retried once and recorded in the benchmark. A cleanup failure makes the command exit 2.

`--keep` skips teardown and marks the benchmark as kept for debugging; remove those resources manually before the next full run.

## Live gate

A successful live harness run on the configured AWS and Aliyun resources is the release gate for these pairs. The fast suite does not replace it. If credentials are unavailable, the live gate remains open; do not report it as passed.
