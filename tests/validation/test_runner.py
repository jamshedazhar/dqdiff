def test_build_mapping_contains_runtime_and_no_secrets():
    from pathlib import Path

    from e2e_lib.cases import Case, ExpectedResult, RunCase
    from e2e_lib.config import load_config
    from e2e_lib.runner import build_mapping

    config = load_config(
        Path("scripts/validation/e2e_config.yaml"),
        {
            "DQDIFF_GLUE_BUCKET": "bucket",
            "DQDIFF_PAIMON_CATALOG": "catalog",
            "DQDIFF_MAXCOMPUTE_PROJECT": "project",
        },
    )
    case = Case(
        "orders_clean",
        "tpch",
        "e2e_tpch_orders",
        "e2e_tpch_orders",
        key=("o_orderkey",),
        expected=ExpectedResult("clean", 0),
    )
    pair = config.run.pairs[0]
    mapping = build_mapping(config, RunCase(pair, case), Path(".tmp"))

    assert mapping["runtime"]["duckdb_memory_limit"] == "1GB"
    assert mapping["runtime"]["rss_guard_percent"] == 60
    assert mapping["tables"][0]["key"] == ["o_orderkey"]
    assert "password" not in str(mapping).lower()
    assert "secret" not in str(mapping).lower()


def test_classify_accepts_expected_incompatible_exit_2():
    from e2e_lib.cases import ExpectedResult
    from e2e_lib.runner import classify

    expected = ExpectedResult("incompatible", 2)
    passed, failure_kind, error = classify({"status": "error", "tables": [{"status": "incompatible"}]}, 2, expected)

    assert passed is True
    assert failure_kind is None
    assert error is None


def test_classify_rejects_unexpected_exit_2_as_runtime():
    from e2e_lib.cases import ExpectedResult
    from e2e_lib.runner import classify

    passed, failure_kind, error = classify(None, 2, ExpectedResult("clean", 0))

    assert passed is False
    assert failure_kind == "runtime"
    assert "exit 2" in error


def test_classify_rejects_wrong_mismatch_counts():
    from e2e_lib.cases import ExpectedResult
    from e2e_lib.runner import classify

    expected = ExpectedResult("mismatch", 1, different=1, left_only=1, right_only=1)
    passed, failure_kind, _error = classify(
        {"status": "mismatch", "tables": [{"status": "mismatch", "different": 2, "left_only": 1, "right_only": 1}]},
        1,
        expected,
    )

    assert passed is False
    assert failure_kind == "scenario"


def _config():
    from pathlib import Path

    from e2e_lib.config import load_config

    return load_config(
        Path("scripts/validation/e2e_config.yaml"),
        {
            "DQDIFF_GLUE_BUCKET": "bucket",
            "DQDIFF_PAIMON_CATALOG": "catalog",
            "DQDIFF_MAXCOMPUTE_PROJECT": "project",
        },
    )


def test_verify_runtime_accepts_matching_report():
    from e2e_lib.runner import verify_runtime

    config = _config()
    report = {
        "runtime": {
            "duckdb_memory_limit": "1GB",
            "rss_guard_percent": 60,
            "threads": 4,
            "peak_rss_bytes": 500,
        }
    }

    passed, error = verify_runtime(report, config, external_peak=0, total_bytes=10_000)

    assert passed is True
    assert error is None


def test_verify_runtime_rejects_missing_or_mismatched_report():
    from e2e_lib.runner import verify_runtime

    config = _config()
    missing, missing_error = verify_runtime({}, config, total_bytes=10_000)
    mismatch, mismatch_error = verify_runtime(
        {"runtime": {"duckdb_memory_limit": "2GB", "rss_guard_percent": 60, "threads": 4, "peak_rss_bytes": 1}},
        config,
        total_bytes=10_000,
    )

    assert missing is False
    assert "runtime" in missing_error
    assert mismatch is False
    assert "memory limit" in mismatch_error


def test_classify_incompatible_requires_no_data_scan():
    from e2e_lib.cases import ExpectedResult
    from e2e_lib.runner import classify

    passed, failure_kind, error = classify(
        {"status": "error", "tables": [{"status": "incompatible", "rows_scanned": 1, "chunks": 1}]},
        2,
        ExpectedResult("incompatible", 2),
    )

    assert passed is False
    assert failure_kind == "scenario"
    assert "scan" in error


def test_verify_runtime_rejects_peak_over_guard():
    from e2e_lib.runner import verify_runtime

    config = _config()
    report = {
        "runtime": {
            "duckdb_memory_limit": "1GB",
            "rss_guard_percent": 60,
            "threads": 4,
            "peak_rss_bytes": 7000,
        }
    }

    passed, error = verify_runtime(report, config, external_peak=0, total_bytes=10_000)

    assert passed is False
    assert "peak" in error
