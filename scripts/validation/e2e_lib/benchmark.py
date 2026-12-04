import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class SeedStat:
    system: str
    table: str
    rows: int
    bytes_written: int
    duration_ms: int
    status: str
    error: str | None = None


@dataclass
class RunStat:
    pair: str
    dataset: str
    case: str
    expected: str
    actual: str
    passed: bool
    failure_kind: str | None
    rows_scanned: int
    chunks: int
    identical: int
    different: int
    left_only: int
    right_only: int
    duplicate_keys: int
    duration_ms: int
    configured_memory_limit: str
    observed_memory_limit: str
    rss_guard_percent: int
    peak_rss_bytes: int
    staged_bytes: int
    exit_code: int
    report_path: str
    error: str | None = None


@dataclass
class CleanupStat:
    resource: str
    action: str
    status: str
    error: str | None = None


@dataclass
class Benchmark:
    meta: dict[str, object]
    preflight: dict[str, object]
    coverage: dict[str, object]
    seeds: list[SeedStat]
    runs: list[RunStat]
    cleanup: list[CleanupStat]
    totals: dict[str, object]


def _text(value: object) -> str:
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, default=str).replace("|", "\\|").replace("\n", " ")
    return str(value).replace("|", "\\|").replace("\n", " ")


def _table(headers: list[str], rows: list[list[object]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(_text(value) for value in row) + " |")
    return "\n".join(lines)


def _kv_table(values: dict[str, object]) -> str:
    return _table(["key", "value"], [[key, value] for key, value in values.items()])


def render_markdown(benchmark: Benchmark, json_name: str = "e2e-benchmark.json") -> str:
    lines = ["# dqdiff E2E benchmark", "", "## Header", "", _kv_table(benchmark.meta), ""]
    lines.extend(["## Preflight", "", _kv_table(benchmark.preflight), ""])
    lines.extend(
        [
            "## Seeding",
            "",
            _table(
                ["system", "table", "rows", "bytes", "duration_ms", "status", "error"],
                [
                    [
                        seed.system,
                        seed.table,
                        seed.rows,
                        seed.bytes_written,
                        seed.duration_ms,
                        seed.status,
                        seed.error or "",
                    ]
                    for seed in benchmark.seeds
                ],
            ),
            "",
        ]
    )
    lines.extend(
        [
            "## Scenario results",
            "",
            _table(
                [
                    "pair",
                    "dataset",
                    "case",
                    "expected",
                    "actual",
                    "pass",
                    "failure_kind",
                    "rows_scanned",
                    "chunks",
                    "identical",
                    "different",
                    "left_only",
                    "right_only",
                    "duplicate_keys",
                    "duration_ms",
                    "peak_rss_bytes",
                    "staged_bytes",
                    "exit_code",
                    "report",
                ],
                [
                    [
                        run.pair,
                        run.dataset,
                        run.case,
                        run.expected,
                        run.actual,
                        run.passed,
                        run.failure_kind or "",
                        run.rows_scanned,
                        run.chunks,
                        run.identical,
                        run.different,
                        run.left_only,
                        run.right_only,
                        run.duplicate_keys,
                        run.duration_ms,
                        run.peak_rss_bytes,
                        run.staged_bytes,
                        run.exit_code,
                        run.report_path,
                    ]
                    for run in benchmark.runs
                ],
            ),
            "",
        ]
    )
    lines.extend(
        [
            "## Memory proof",
            "",
            _table(
                ["pair", "case", "configured_limit", "observed_limit", "rss_guard_percent", "peak_rss_bytes", "pass"],
                [
                    [
                        run.pair,
                        run.case,
                        run.configured_memory_limit,
                        run.observed_memory_limit,
                        run.rss_guard_percent,
                        run.peak_rss_bytes,
                        run.passed,
                    ]
                    for run in benchmark.runs
                ],
            ),
            "",
        ]
    )
    lines.extend(
        [
            "## Coverage",
            "",
            _table(["key", "value"], [[key, value] for key, value in benchmark.coverage.items()]),
            "",
        ]
    )
    lines.extend(
        [
            "## Cleanup",
            "",
            _table(
                ["resource", "action", "status", "error"],
                [[item.resource, item.action, item.status, item.error or ""] for item in benchmark.cleanup],
            ),
            "",
        ]
    )
    lines.extend(["## Totals", "", _kv_table(benchmark.totals), ""])
    lines.extend(
        [
            "## Machine-readable data",
            "",
            f"Full per-run data: [`{json_name}`]({json_name})",
            "",
        ]
    )
    return "\n".join(lines)


def write_benchmark(path: Path, benchmark: Benchmark) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    json_path = path.with_suffix(".json")
    json_path.write_text(json.dumps(asdict(benchmark), indent=2, default=str), encoding="utf-8", newline="\n")
    path.write_text(render_markdown(benchmark, json_name=json_path.name), encoding="utf-8", newline="\n")
