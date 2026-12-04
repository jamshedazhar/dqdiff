import json


def test_benchmark_writes_markdown_and_separate_json(tmp_path):
    from e2e_lib.benchmark import Benchmark, CleanupStat, RunStat, SeedStat, write_benchmark

    benchmark = Benchmark(
        meta={"run_id": "r1", "memory_limit": "1GB", "datasets": ["tpch", "tlc"]},
        preflight={"connectors": "ready", "container_runtime": "podman", "observed_memory_limit": "1.0 GiB"},
        coverage={"aws_hive": {"source": 4, "destination": 2}},
        seeds=[SeedStat("glue_hive", "e2e_tpch_orders", 1500, 4096, 100, "ok")],
        runs=[
            RunStat(
                "hive_to_paimon",
                "tpch",
                "orders_clean",
                "clean",
                "clean",
                True,
                None,
                3000,
                2,
                1500,
                0,
                0,
                0,
                0,
                1200,
                "1GB",
                "1.0 GiB",
                60,
                100_000_000,
                0,
                0,
                "runs/r1/reports/1.json",
            )
        ],
        cleanup=[CleanupStat("glue_hive", "drop_database", "ok")],
        totals={"passed": 1, "failed": 0},
    )

    path = tmp_path / "benchmark.md"
    write_benchmark(path, benchmark)
    text = path.read_text(encoding="utf-8")
    payload = json.loads((tmp_path / "benchmark.json").read_text(encoding="utf-8"))

    assert "# dqdiff E2E benchmark" in text
    assert "## Seeding" in text
    assert "## Scenario results" in text
    assert "## Memory proof" in text
    assert "## Coverage" in text
    assert "## Cleanup" in text
    assert "## Totals" in text
    assert "## Machine-readable data" in text
    assert "hive_to_paimon" in text
    assert "benchmark.json" in text
    assert "```json" not in text
    assert payload["meta"]["run_id"] == "r1"
    assert payload["runs"][0]["case"] == "orders_clean"
    assert b"\r\n" not in path.read_bytes()
    assert b"\r\n" not in (tmp_path / "benchmark.json").read_bytes()


def test_benchmark_does_not_include_secret_values():
    from e2e_lib.benchmark import Benchmark, render_markdown

    text = render_markdown(
        Benchmark(
            meta={"run_id": "r1", "credential_source": "env"},
            preflight={},
            coverage={},
            seeds=[],
            runs=[],
            cleanup=[],
            totals={},
        )
    )

    assert "secret-password" not in text
    assert "access_key_secret" not in text
