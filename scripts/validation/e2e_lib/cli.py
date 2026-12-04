import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import uuid
from pathlib import Path

import duckdb
import psutil
import pyarrow as pa
import yaml

from dqdiff import __version__
from dqdiff.runtime.duckdb_session import DuckDBSession
from e2e_lib.benchmark import Benchmark, CleanupStat, RunStat, SeedStat, write_benchmark
from e2e_lib.cases import RunCase, expand_cases
from e2e_lib.cleanup import CleanupStack
from e2e_lib.config import ConfigError, HarnessConfig, load_config
from e2e_lib.datasets import EdgeDataset, TableSource, TlcDataset, TpcdsDataset, TpchDataset
from e2e_lib.runner import CaseRunner, build_mapping
from e2e_lib.seed_aws import AwsSeeder
from e2e_lib.seed_maxcompute import MaxComputeSeeder
from e2e_lib.seed_mssql import MssqlSeeder
from e2e_lib.seed_paimon import PaimonSeeder

ALL_DATASETS = ["tpch", "tpcds", "tlc", "edge"]
CONNECTION_SYSTEM = {
    "aws_hive": "glue_hive",
    "aws_iceberg": "glue_iceberg",
    "dlf_paimon": "dlf_paimon",
    "maxcompute": "maxcompute",
    "mssql": "mssql",
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dqdiff-e2e")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--dataset", default="all")
    parser.add_argument("--pair", default="")
    parser.add_argument("--case", default="")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--benchmark", type=Path)
    parser.add_argument("--plan", action="store_true")
    return parser


def _select_datasets(value: str) -> list[str]:
    if value in {"all", "both"}:
        return list(ALL_DATASETS)
    selected = [item.strip() for item in value.split(",") if item.strip()]
    unknown = [item for item in selected if item not in ALL_DATASETS]
    if unknown:
        raise ConfigError(f"unknown datasets: {unknown}")
    if "edge" not in selected:
        selected.append("edge")
    return selected


def _select_pairs(config: HarnessConfig, value: str):
    pairs = config.run.pairs
    if not value:
        return pairs
    wanted = {item.strip() for item in value.split(",") if item.strip()}
    selected = [pair for pair in pairs if pair.id in wanted]
    missing = wanted - {pair.id for pair in selected}
    if missing:
        raise ConfigError(f"unknown pairs: {sorted(missing)}")
    return selected


def _select_cases(runs: list[RunCase], value: str) -> list[RunCase]:
    if not value:
        return runs
    wanted = {item.strip() for item in value.split(",") if item.strip()}
    selected = [run for run in runs if run.case.id in wanted]
    missing = wanted - {run.case.id for run in selected}
    if missing:
        raise ConfigError(f"unknown cases: {sorted(missing)}")
    return selected


def _run_id() -> str:
    return time.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]


def _plan(config: HarnessConfig, runs: list[RunCase], run_id: str) -> int:
    root = config.run.artifacts / "runs" / run_id / "mappings"
    root.mkdir(parents=True, exist_ok=True)
    for run_case in runs:
        mapping = build_mapping(config, run_case, config.runtime.temp_dir, run_id=run_id)
        path = root / f"{run_case.pair.id}__{run_case.case.id}.yaml"
        path.write_text(yaml.safe_dump(mapping, sort_keys=False), encoding="utf-8")
        print(f"{run_case.case.id}\t{run_case.pair.id}\t{run_case.pair.source}\t{run_case.pair.destination}")
    return 0


def _git_commit() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        ).stdout.strip()
    except Exception:
        return "unknown"


def _aliyun_credentials() -> dict[str, str]:
    access = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID")
    secret = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET")
    if access and secret:
        return {"access_key_id": access, "access_key_secret": secret}
    path = Path.home() / ".aliyun" / "config.json"
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            current = payload["current"]
            profile = next(item for item in payload["profiles"] if item["name"] == current)
            return {
                "access_key_id": profile["access_key_id"],
                "access_key_secret": profile["access_key_secret"],
            }
        except Exception as exc:
            raise ConfigError(f"cannot read Aliyun credentials: {exc}") from exc
    raise ConfigError("Aliyun credentials missing: set ALIBABA_CLOUD_ACCESS_KEY_ID and ALIBABA_CLOUD_ACCESS_KEY_SECRET")


def _resolve_aws_account(config: HarnessConfig) -> HarnessConfig:
    if config.aws.account_id:
        return config
    import boto3

    account = boto3.client("sts", region_name=config.aws.region).get_caller_identity()["Account"]
    return config.model_copy(update={"aws": config.aws.model_copy(update={"account_id": account})})


def _preflight(config: HarnessConfig, credentials: dict[str, str]) -> dict:
    connection = duckdb.connect()
    extensions = {}
    try:
        for name in ("glue", "iceberg", "mssql"):
            try:
                connection.execute(f"LOAD {name}").fetchall()
            except Exception:
                connection.execute(f"INSTALL {name}").fetchall()
                connection.execute(f"LOAD {name}").fetchall()
            extensions[name] = "loaded"
        connection_info = duckdb.__version__
    finally:
        connection.close()
    with DuckDBSession(config.runtime) as session:
        observed = session.connection.execute("SELECT current_setting('memory_limit')").fetchone()[0]
        threads = session.connection.execute("SELECT current_setting('threads')").fetchone()[0]
    from dqdiff.cli import _has_module, _installed_extensions
    from dqdiff.connectors.catalog import connector_rows

    needed = {"glue_hive", "glue_iceberg", "paimon", "maxcompute", "mssql"}
    not_ready = [
        name
        for name, _, status, _ in connector_rows(_installed_extensions(), _has_module)
        if name in needed and status != "ready"
    ]
    if not_ready:
        raise ConfigError(f"connectors not ready: {', '.join(sorted(not_ready))}")
    return {
        "duckdb_version": connection_info,
        "dqdiff_version": __version__,
        "extensions": extensions,
        "observed_memory_limit": observed,
        "observed_threads": threads,
        "credential_sources": {
            "aws": "boto3 default chain",
            "aliyun": "environment or ~/.aliyun/config.json",
            "mssql": "generated per-run or DQDIFF_MSSQL_PASSWORD",
        },
        "configured_memory_limit": config.runtime.duckdb_memory_limit,
        "rss_guard_percent": config.runtime.rss_guard_percent,
        "max_rows_per_chunk": config.runtime.max_rows_per_chunk,
        "max_temp_bytes": config.runtime.max_temp_bytes,
        "threads": config.runtime.threads,
        "total_ram_bytes": psutil.virtual_memory().total,
    }


def _datasets(config: HarnessConfig, datasets: list[str], artifacts: Path) -> dict:
    cache = artifacts / "cache"
    result = {}
    if "tpch" in datasets:
        result["tpch"] = TpchDataset(
            config.datasets.tpch.orders_sf,
            config.datasets.tpch.volume_lineitem_sf,
            config.runtime.temp_dir,
        )
    if "tpcds" in datasets:
        result["tpcds"] = TpcdsDataset(config.datasets.tpcds.store_sales_sf)
    if "tlc" in datasets:
        result["tlc"] = TlcDataset(
            config.datasets.tlc.url,
            cache,
            config.datasets.tlc.light_rows,
            config.datasets.tlc.volume_rows,
        )
    if "edge" in datasets:
        result["edge"] = EdgeDataset(config.datasets.edge.light_rows)
    return result


def _needed_systems(runs: list[RunCase]) -> dict[str, dict[str, set[str]]]:
    needed: dict[str, dict[str, set[str]]] = {}
    for run_case in runs:
        dataset = run_case.case.dataset
        table = run_case.case.source_table
        needed.setdefault(dataset, {}).setdefault(table, set()).add(CONNECTION_SYSTEM[run_case.pair.source])
        table = run_case.case.destination_table
        needed.setdefault(dataset, {}).setdefault(table, set()).add(CONNECTION_SYSTEM[run_case.pair.destination])
    return needed


def _seed_one(system: str, table: str, source: TableSource, seeders: dict[str, object]) -> SeedStat:
    if system == "glue_hive":
        return seeders["aws"].seed_hive(table, source)
    if system == "glue_iceberg":
        return seeders["aws"].seed_iceberg(table, source)
    if system == "dlf_paimon":
        return seeders["paimon"].seed(table, source)
    if system == "maxcompute":
        return seeders["maxcompute"].seed(table, source)
    if system == "mssql":
        return seeders["mssql"].seed(table, source)
    raise ValueError(f"unknown system: {system}")


def _smoke(seeders: dict[str, object]) -> list[SeedStat]:
    source = TableSource(
        name="e2e_smoke",
        schema=pa.schema([pa.field("id", pa.int64())]),
        rows=2,
        batches=lambda: iter([pa.record_batch({"id": [1, 2]})]),
    )
    stats = [seeders["aws"].seed_hive("e2e_smoke", source, verify_read=True)]
    for system in ("glue_iceberg", "dlf_paimon", "maxcompute", "mssql"):
        stat = _seed_one(system, "e2e_smoke", source, seeders)
        stats.append(stat)
        if stat.status != "ok":
            raise RuntimeError(f"smoke seed failed for {system}: {stat.error}")
    if stats[0].status != "ok":
        raise RuntimeError(f"smoke seed failed for glue_hive: {stats[0].error}")
    return stats


def _env(config: HarnessConfig, credentials: dict[str, str], mssql_password: str) -> dict[str, str]:
    env = dict(os.environ)
    env["DQDIFF_DLF_PAIMON_ACCESS_KEY_ID"] = credentials["access_key_id"]
    env["DQDIFF_DLF_PAIMON_ACCESS_KEY_SECRET"] = credentials["access_key_secret"]
    env["DQDIFF_MAXCOMPUTE_ACCESS_KEY_ID"] = credentials["access_key_id"]
    env["DQDIFF_MAXCOMPUTE_ACCESS_KEY_SECRET"] = credentials["access_key_secret"]
    env["DQDIFF_MSSQL_USER"] = config.mssql.user
    env["DQDIFF_MSSQL_PASSWORD"] = mssql_password
    return env


def _coverage(runs: list[RunCase]) -> dict:
    coverage: dict[str, dict[str, int]] = {}
    for run_case in runs:
        for role, connection in (("source", run_case.pair.source), ("destination", run_case.pair.destination)):
            coverage.setdefault(connection, {"source": 0, "destination": 0})[role] += 1
    return coverage


def _meta(config: HarnessConfig, run_id: str, datasets: list[str], pairs: list) -> dict:
    payload = config.model_dump(mode="json")
    return {
        "run_id": run_id,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "git_commit": _git_commit(),
        "host": platform.node(),
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "dqdiff": __version__,
        "region": config.aws.region,
        "datasets": datasets,
        "pairs": [pair.id for pair in pairs],
        "runtime": {
            "duckdb_memory_limit": config.runtime.duckdb_memory_limit,
            "rss_guard_percent": config.runtime.rss_guard_percent,
            "threads": config.runtime.threads,
            "max_rows_per_chunk": config.runtime.max_rows_per_chunk,
            "max_temp_bytes": config.runtime.max_temp_bytes,
        },
        "config_hash": hashlib.md5(json.dumps(payload, sort_keys=True).encode()).hexdigest(),
    }


def _add_run(runs: list[RunStat], result, config: HarnessConfig, observed: str) -> None:
    report = result.report or {}
    tables = report.get("tables") or [{}]
    table = tables[0]
    runtime = report.get("runtime") or {}
    peak = max(result.peak_rss_bytes, int(runtime.get("peak_rss_bytes") or 0))
    observed = str(runtime.get("duckdb_memory_limit") or observed)
    runs.append(
        RunStat(
            pair=result.case.pair.id,
            dataset=result.case.case.dataset,
            case=result.case.case.id,
            expected=result.case.case.expected.status,
            actual=table.get("status", "error"),
            passed=result.passed,
            failure_kind=result.failure_kind,
            rows_scanned=int(table.get("rows_scanned") or 0),
            chunks=int(table.get("chunks") or 0),
            identical=int(table.get("identical") or 0),
            different=int(table.get("different") or 0),
            left_only=int(table.get("left_only") or 0),
            right_only=int(table.get("right_only") or 0),
            duplicate_keys=int(table.get("duplicate_keys") or 0),
            duration_ms=result.duration_ms,
            configured_memory_limit=config.runtime.duckdb_memory_limit,
            observed_memory_limit=observed,
            rss_guard_percent=config.runtime.rss_guard_percent,
            peak_rss_bytes=peak,
            staged_bytes=int(report.get("staged_bytes") or 0),
            exit_code=result.exit_code,
            report_path=str(result.report_path),
            error=result.error,
        )
    )


def _execute(config: HarnessConfig, runs: list[RunCase], datasets: list[str], pairs: list, args) -> int:
    run_id = _run_id()
    artifacts = config.run.artifacts
    benchmark_path = args.benchmark or config.run.benchmark
    credentials = _aliyun_credentials()
    config = _resolve_aws_account(config)
    preflight = _preflight(config, credentials)
    benchmark = Benchmark(
        meta=_meta(config, run_id, datasets, pairs),
        preflight=preflight,
        coverage=_coverage(runs),
        seeds=[],
        runs=[],
        cleanup=[],
        totals={},
    )
    cleanup = CleanupStack()
    seeders: dict[str, object] = {}
    run_stats: list[RunStat] = []
    kept = False
    try:
        aws = AwsSeeder(config.aws, run_id)
        paimon = PaimonSeeder(config.dlf, credentials, run_id)
        maxcompute = MaxComputeSeeder(config.maxcompute, credentials, run_id)
        mssql = MssqlSeeder(config.mssql, run_id)
        seeders = {"aws": aws, "paimon": paimon, "maxcompute": maxcompute, "mssql": mssql}
        cleanup.push("mssql", mssql.cleanup)
        cleanup.push("maxcompute", maxcompute.cleanup)
        cleanup.push("paimon", paimon.cleanup)
        cleanup.push("aws", aws.cleanup)

        aws.preflight()
        paimon.preflight()
        maxcompute.preflight()
        mssql.start()
        mssql.prepare()
        aws.prepare()
        paimon.prepare()
        maxcompute.prepare()
        maxcompute.preflight_types()
        benchmark.seeds.extend(_smoke(seeders))

        providers = _datasets(config, datasets, artifacts)
        needed = _needed_systems(runs)
        try:
            for dataset_name, tables in needed.items():
                provider = providers[dataset_name]
                available = provider.table_sources(include_volume=not args.quick)
                for table, systems in sorted(tables.items()):
                    if table not in available:
                        raise RuntimeError(f"dataset {dataset_name} did not provide table {table}")
                    for system in sorted(systems):
                        stat = _seed_one(system, table, available[table], seeders)
                        benchmark.seeds.append(stat)
                        if stat.status != "ok":
                            raise RuntimeError(f"seed failed for {system}/{table}: {stat.error}")
        finally:
            for provider in providers.values():
                provider.close()

        runner = CaseRunner(config, run_id, artifacts, _env(config, credentials, mssql.password))
        for run_case in runs:
            result = runner.run(run_case)
            _add_run(run_stats, result, config, preflight["observed_memory_limit"])
            print(f"{result.case.pair.id}\t{result.case.case.id}\t{'pass' if result.passed else 'FAIL'}")
    finally:
        if args.keep:
            kept = True
            cleanup_stats = [CleanupStat("resources", "keep", "ok", "kept for debugging")]
        else:
            cleanup_stats = cleanup.run()
        benchmark.runs = run_stats
        benchmark.cleanup = cleanup_stats
        benchmark.totals = {
            "passed": sum(1 for run in run_stats if run.passed),
            "failed": sum(1 for run in run_stats if not run.passed),
            "seed_ok": sum(1 for seed in benchmark.seeds if seed.status == "ok"),
            "seed_failed": sum(1 for seed in benchmark.seeds if seed.status != "ok"),
            "duration_ms": sum(run.duration_ms for run in run_stats),
            "max_peak_rss_bytes": max((run.peak_rss_bytes for run in run_stats), default=0),
            "staged_bytes": sum(run.staged_bytes for run in run_stats),
            "kept": kept,
        }
        write_benchmark(benchmark_path, benchmark)
        print(f"benchmark: {benchmark_path}")

    if any(run.failure_kind == "config" for run in run_stats):
        return 3
    if any(run.failure_kind == "runtime" for run in run_stats):
        return 2
    if any(stat.status == "failed" for stat in cleanup_stats):
        return 2
    if any(not run.passed for run in run_stats):
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 3
    try:
        config = load_config(args.config, os.environ)
        datasets = _select_datasets(args.dataset)
        pairs = _select_pairs(config, args.pair)
        runs = _select_cases(expand_cases(datasets, pairs, include_volume=not args.quick), args.case)
        if args.plan:
            return _plan(config, runs, _run_id())
        if not runs:
            raise ConfigError("no cases selected")
        return _execute(config, runs, datasets, pairs, args)
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
