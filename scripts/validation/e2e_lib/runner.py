import contextlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import psutil
import yaml

from dqdiff.security.redact import redact_sql, redact_text
from e2e_lib.cases import ExpectedResult, RunCase, matches
from e2e_lib.config import HarnessConfig
from e2e_lib.seed_mssql import mssql_connection_options


@dataclass
class RunResult:
    case: RunCase
    mapping_path: Path
    report_path: Path
    exit_code: int
    stdout: str
    duration_ms: int
    peak_rss_bytes: int
    report: dict | None
    passed: bool
    failure_kind: str | None
    error: str | None


def build_connections(config: HarnessConfig) -> dict[str, dict]:
    aws_common = {"region": config.aws.region}
    if config.aws.account_id:
        aws_common["account_id"] = config.aws.account_id
    mssql = mssql_connection_options(config.mssql)
    return {
        "aws_hive": {"type": "glue_hive", "options": {**aws_common, "alias": "aws_hive"}},
        "aws_iceberg": {"type": "glue_iceberg", "options": {**aws_common, "alias": "aws_iceberg"}},
        "dlf_paimon": {
            "type": "dlf_paimon",
            "options": {
                "region": config.dlf.region,
                "catalog": config.dlf.catalog,
                "endpoint": config.dlf.endpoint,
                "oss_endpoint": config.dlf.oss_endpoint,
            },
        },
        "maxcompute": {
            "type": "maxcompute",
            "options": {"project": config.maxcompute.project, "endpoint": config.maxcompute.endpoint},
        },
        "mssql": {"type": "mssql", "options": mssql},
    }


def _table_ref(
    config: HarnessConfig,
    connection: str,
    table: str,
    run_id: str,
) -> dict[str, str]:
    hive = f"{config.aws.hive_database_prefix}_{run_id}_hive"
    iceberg = f"{config.aws.iceberg_namespace_prefix}_{run_id}_iceberg"
    paimon = f"dqdiff_e2e_{run_id}"
    if connection == "aws_hive":
        return {"connection": connection, "database": hive, "table": table}
    if connection == "aws_iceberg":
        return {"connection": connection, "database": iceberg, "table": table}
    if connection == "dlf_paimon":
        return {"connection": connection, "database": paimon, "table": table}
    if connection == "maxcompute":
        return {"connection": connection, "table": f"dqdiff_e2e_{run_id}_{table}"}
    if connection == "mssql":
        return {"connection": connection, "table": table}
    raise ValueError(f"unknown connection: {connection}")


def build_mapping(
    config: HarnessConfig,
    run_case: RunCase,
    temp_dir: Path,
    run_id: str | None = None,
) -> dict:
    run_id = run_id or "test"
    case = run_case.case
    source = _table_ref(config, run_case.pair.source, case.source_table, run_id)
    destination = _table_ref(config, run_case.pair.destination, case.destination_table, run_id)
    if case.where:
        source["where"] = case.where
        destination["where"] = case.where
    table: dict[str, object] = {
        "name": case.id,
        "source": source,
        "destination": destination,
        "mode": case.mode,
    }
    if case.key:
        table["key"] = list(case.key)
    if case.chunk_by:
        table["chunk_by"] = case.chunk_by
    if case.single_chunk:
        table["single_chunk"] = True
    if case.column_map:
        table["column_map"] = case.column_map
    if case.compare:
        table["compare"] = case.compare
    runtime = config.runtime.model_dump(mode="json")
    runtime["temp_dir"] = str(temp_dir)
    return {"connections": build_connections(config), "runtime": runtime, "tables": [table]}


def classify(report: dict | None, exit_code: int, expected: ExpectedResult) -> tuple[bool, str | None, str | None]:
    if report is None:
        kind = "config" if exit_code == 3 else "runtime"
        return False, kind, f"dqdiff exit {exit_code} without a report"
    tables = report.get("tables") or []
    if not tables:
        return False, "scenario", "dqdiff report has no tables"
    table = tables[0]
    if expected.status == "incompatible":
        if exit_code != 2:
            kind = "config" if exit_code == 3 else "scenario"
            return False, kind, f"expected incompatible exit 2, got exit {exit_code}"
        if table.get("status") != "incompatible" or report.get("status") != "error":
            return False, "scenario", f"expected incompatible report, got {table.get('status')!r}"
        if int(table.get("rows_scanned") or 0) != 0 or int(table.get("chunks") or 0) != 0:
            return False, "scenario", "incompatible schema must stop before any data scan"
        return True, None, None
    if exit_code in (2, 3):
        kind = "runtime" if exit_code == 2 else "config"
        return False, kind, f"dqdiff exited {exit_code}: {table.get('error') or report.get('status')}"
    passed, reason = matches(table, expected)
    if not passed:
        return False, "scenario", reason
    if exit_code != expected.exit_code:
        return False, "scenario", f"exit {exit_code} != {expected.exit_code}"
    return True, None, None


def verify_runtime(
    report: dict | None,
    config: HarnessConfig,
    external_peak: int = 0,
    total_bytes: int | None = None,
) -> tuple[bool, str | None]:
    if not report:
        return False, "report is missing the runtime proof"
    runtime = report.get("runtime")
    if not isinstance(runtime, dict):
        return False, "report has no runtime block"
    if runtime.get("duckdb_memory_limit") != config.runtime.duckdb_memory_limit:
        return False, (
            f"memory limit mismatch: report {runtime.get('duckdb_memory_limit')!r} "
            f"!= config {config.runtime.duckdb_memory_limit!r}"
        )
    if int(runtime.get("rss_guard_percent") or -1) != config.runtime.rss_guard_percent:
        return False, "RSS guard percent mismatch in report"
    if int(runtime.get("threads") or -1) != config.runtime.threads:
        return False, "threads mismatch in report"
    peak = max(int(runtime.get("peak_rss_bytes") or 0), external_peak)
    total = total_bytes if total_bytes is not None else psutil.virtual_memory().total
    guard = int(total * config.runtime.rss_guard_percent / 100)
    if peak > guard:
        return False, f"reported peak {peak} exceeds RSS guard {guard}"
    return True, None


def sample_peak_rss(pid: int, poll: Callable[[], int | None], interval: float = 0.25) -> int:
    peak = 0
    try:
        process = psutil.Process(pid)
    except psutil.NoSuchProcess:
        return 0
    while poll() is None:
        try:
            peak = max(peak, process.memory_info().rss)
        except psutil.NoSuchProcess:
            break
        time.sleep(interval)
    with contextlib.suppress(psutil.NoSuchProcess):
        peak = max(peak, process.memory_info().rss)
    return peak


class CaseRunner:
    def __init__(self, config: HarnessConfig, run_id: str, artifacts: Path, env: dict[str, str]) -> None:
        self.config = config
        self.run_id = run_id
        self.artifacts = artifacts
        self.env = env
        markers = ("password", "secret", "access_key", "api_key", "token")
        self.secrets = {key: value for key, value in env.items() if any(marker in key.lower() for marker in markers)}

    def _script(self) -> str:
        candidate = Path(sys.executable).with_name("dqdiff.exe" if os.name == "nt" else "dqdiff")
        if candidate.exists():
            return str(candidate)
        found = shutil.which("dqdiff")
        return found or "dqdiff"

    def run(self, run_case: RunCase) -> RunResult:
        case = run_case.case
        root = self.artifacts / "runs" / self.run_id
        mapping_path = root / "mappings" / f"{run_case.pair.id}__{case.id}.yaml"
        state_path = root / "state" / f"{run_case.pair.id}__{case.id}.duckdb"
        report_path = root / "reports" / f"{run_case.pair.id}__{case.id}.json"
        log_path = root / "logs" / f"{run_case.pair.id}__{case.id}.log"
        temp_dir = root / "tmp" / f"{run_case.pair.id}__{case.id}"
        for path in (mapping_path, state_path, report_path, log_path):
            path.parent.mkdir(parents=True, exist_ok=True)
        temp_dir.mkdir(parents=True, exist_ok=True)
        mapping_path.write_text(
            yaml.safe_dump(
                build_mapping(self.config, run_case, temp_dir, run_id=self.run_id),
                sort_keys=False,
            ),
            encoding="utf-8",
            newline="\n",
        )
        command = [
            self._script(),
            "run",
            "--mapping",
            str(mapping_path),
            "--state",
            str(state_path),
            "--report",
            str(report_path),
            "--log-queries",
        ]
        started = time.perf_counter()
        process: subprocess.Popen[str] | None = None
        stdout_pipe = None
        reader: threading.Thread | None = None
        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env={**os.environ, **self.env},
            )
            stdout_pipe = process.stdout
            if stdout_pipe is None:
                raise RuntimeError("subprocess stdout pipe is unavailable")
            pipe = stdout_pipe
            prefix = f"[{run_case.pair.id}/{case.id}] "
            output: list[str] = []

            def pump() -> None:
                try:
                    for line in pipe:
                        redacted = redact_sql(line.rstrip("\n"), {"env": self.secrets})
                        output.append(redacted)
                        print(prefix + redacted, flush=True)
                except (OSError, ValueError):
                    pass

            reader = threading.Thread(target=pump, name=f"e2e-log-{case.id}", daemon=True)
            reader.start()
            peak = sample_peak_rss(process.pid, process.poll)
            process.wait()
            reader.join(timeout=5)
            stdout = "\n".join(output)
            exit_code = process.returncode or 0
        except Exception as exc:
            return RunResult(
                case=run_case,
                mapping_path=mapping_path,
                report_path=report_path,
                exit_code=-1,
                stdout="",
                duration_ms=int((time.perf_counter() - started) * 1000),
                peak_rss_bytes=0,
                report=None,
                passed=False,
                failure_kind="runtime",
                error=redact_text(str(exc), {"env": self.secrets}),
            )
        finally:
            if process is not None:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        with contextlib.suppress(subprocess.TimeoutExpired):
                            process.wait(timeout=5)
                if stdout_pipe is not None:
                    with contextlib.suppress(Exception):
                        stdout_pipe.close()
            if reader is not None and reader.is_alive():
                reader.join(timeout=5)
        report = None
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            report = None
        passed, failure_kind, error = classify(report, exit_code, case.expected)
        memory_ok, memory_error = verify_runtime(report, self.config, peak)
        if not memory_ok:
            passed = False
            failure_kind = "runtime"
            error = memory_error
        redacted_out = redact_text(stdout, {"env": self.secrets})
        log_path.write_text(redacted_out + "\n", encoding="utf-8", newline="\n")
        return RunResult(
            case=run_case,
            mapping_path=mapping_path,
            report_path=report_path,
            exit_code=exit_code,
            stdout=redacted_out,
            duration_ms=int((time.perf_counter() - started) * 1000),
            peak_rss_bytes=peak,
            report=report,
            passed=passed,
            failure_kind=failure_kind,
            error=error,
        )
