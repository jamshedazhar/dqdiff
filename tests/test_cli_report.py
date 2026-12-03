from pathlib import Path

from typer.testing import CliRunner

from dqdiff.cli import app
from dqdiff.engine.orchestrator import RunReport, TableOutcome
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
