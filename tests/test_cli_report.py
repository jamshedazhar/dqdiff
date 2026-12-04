from pathlib import Path

from typer.testing import CliRunner

from dqdiff.cli import app
from dqdiff.engine.orchestrator import RunReport, RuntimeStats, TableOutcome
from dqdiff.report.json import format_json
from dqdiff.report.summary import format_summary


def mapping(path: Path) -> Path:
    path.write_text(
        """
connections:
  src: {type: fake}
  dst: {type: fake}
runtime:
  temp_dir: .tmp
tables:
  - name: sales.orders
    source: {connection: src, table: orders}
    destination: {connection: dst, table: orders}
    key: id
""".strip(),
        encoding="utf-8",
    )
    return path


def test_dry_run_lists_tables_without_connecting(tmp_path):
    result = CliRunner().invoke(app, ["dry-run", "--mapping", str(mapping(tmp_path / "m.yaml"))])

    assert result.exit_code == 0
    assert "sales.orders" in result.stdout
    assert "src -> dst" in result.stdout


def test_dry_run_prints_redacted_sql(tmp_path):
    path = tmp_path / "m.yaml"
    path.write_text(
        """
connections:
  src: {type: postgres, options: {host: db.example.com, database: sales}}
  dst: {type: mysql, options: {host: db.example.com, database: sales}}
tables:
  - name: orders
    source: {connection: src, database: public, table: orders, where: "dt = '2026-12-01'"}
    destination: {connection: dst, database: sales, table: orders}
    key: id
""".strip(),
        encoding="utf-8",
    )

    result = CliRunner().invoke(app, ["dry-run", "--mapping", str(path)])

    assert result.exit_code == 0
    assert '"public"."orders"' in result.stdout
    assert "`sales`.`orders`" in result.stdout
    assert "WHERE dt = '2026-12-01'" in result.stdout


def test_resume_requires_run_id(tmp_path):
    result = CliRunner().invoke(
        app,
        ["run", "--mapping", str(mapping(tmp_path / "m.yaml")), "--resume"],
    )

    assert result.exit_code == 3
    assert "requires --run-id" in result.stderr


def test_report_json_contains_hash_window_and_table_counts():
    report = RunReport(
        "r1",
        "mismatch",
        [
            TableOutcome(
                "sales.orders",
                "mismatch",
                chunks=2,
                identical=7,
                different=3,
                left_only=1,
                duplicate_keys=1,
                rows_scanned=20,
                schema_status="compatible",
                elapsed_ms=12,
            )
        ],
        hash_function="md5",
        hash_version=2,
        started_at="2026-12-03T00:00:00+00:00",
        finished_at="2026-12-03T00:00:01+00:00",
        duration_ms=1000,
        staged_bytes=4096,
    )

    payload = format_json(report)

    assert '"hash":' in payload
    assert '"version": 2' in payload
    assert '"window":' in payload
    assert '"staged_bytes": 4096' in payload
    assert '"identical": 7' in payload
    assert '"rows_scanned": 20' in payload


def test_summary_format():
    report = RunReport(
        "r1",
        "mismatch",
        [TableOutcome("sales.orders", "mismatch", chunks=2, different=3, left_only=1)],
    )

    text = format_summary(report)

    assert "r1" in text
    assert "sales.orders" in text
    assert "mismatch" in text
    assert "different=3" in text


def test_report_json_and_summary_include_runtime_stats():
    runtime = RuntimeStats(
        duckdb_memory_limit="1GB",
        rss_guard_percent=60,
        threads=4,
        max_rows_per_chunk=100000,
        max_temp_bytes="2GB",
        temp_dir=".dqdiff-e2e/tmp",
        peak_rss_bytes=500,
    )
    report = RunReport("r1", "clean", [], runtime=runtime)

    payload = format_json(report)
    text = format_summary(report)

    assert '"runtime":' in payload
    assert '"duckdb_memory_limit": "1GB"' in payload
    assert '"peak_rss_bytes": 500' in payload
    assert "memory_limit=1GB" in text
    assert "peak_rss=500" in text


def test_cleanup_rejects_path_traversal(tmp_path):
    victim = tmp_path.parent / "victim-dir"
    victim.mkdir()

    result = CliRunner().invoke(
        app,
        [
            "cleanup",
            "--state",
            str(tmp_path / "state.duckdb"),
            "--run-id",
            "../victim-dir",
            "--temp-dir",
            str(tmp_path),
        ],
    )

    assert result.exit_code != 0
    assert victim.exists()


def test_cleanup_removes_run_staging(tmp_path):
    run_dir = tmp_path / "staging" / "r1"
    run_dir.mkdir(parents=True)
    (run_dir / "left.parquet").write_bytes(b"x")

    result = CliRunner().invoke(
        app,
        [
            "cleanup",
            "--state",
            str(tmp_path / "state.duckdb"),
            "--run-id",
            "r1",
            "--temp-dir",
            str(tmp_path),
        ],
    )

    assert result.exit_code == 0
    assert not run_dir.exists()
