def test_case_matrix_has_19_cases_and_133_runs():
    from e2e_lib.cases import expand_cases
    from e2e_lib.config import PairConfig

    pairs = [PairConfig(id=f"p{i}", source="aws_hive", destination="dlf_paimon") for i in range(7)]
    runs = expand_cases(["tpch", "tpcds", "tlc", "edge"], pairs, include_volume=True)

    assert len(runs) == 133
    assert {run.case.dataset for run in runs} == {"tpch", "tpcds", "tlc", "edge"}


def test_quick_mode_drops_volume_cases():
    from e2e_lib.cases import expand_cases
    from e2e_lib.config import PairConfig

    pairs = [PairConfig(id=f"p{i}", source="aws_hive", destination="dlf_paimon") for i in range(7)]
    runs = expand_cases(["tpch", "tpcds", "tlc", "edge"], pairs, include_volume=False)

    assert len(runs) == 119
    assert not any(run.case.id.endswith("volume") for run in runs)


def test_schema_case_expects_exit_2():
    from e2e_lib.cases import cases_for

    case = next(case for case in cases_for("edge", include_volume=True) if case.id == "types_schema")
    assert case.expected.status == "incompatible"
    assert case.expected.exit_code == 2


def test_keyless_cases_expect_two_sided_hashes():
    from e2e_lib.cases import cases_for

    for dataset, case_id in (("tlc", "trips_keyless"), ("edge", "types_keyless")):
        case = next(case for case in cases_for(dataset, include_volume=True) if case.id == case_id)
        assert (case.expected.different, case.expected.left_only, case.expected.right_only) == (0, 2, 2)


def test_matches_checks_exact_counts_and_minimums():
    from e2e_lib.cases import ExpectedResult, matches

    expected = ExpectedResult("mismatch", 1, different=1, left_only=1, right_only=1)
    assert matches({"status": "mismatch", "different": 1, "left_only": 1, "right_only": 1}, expected) == (True, None)
    assert matches({"status": "mismatch", "different": 2, "left_only": 1, "right_only": 1}, expected)[0] is False

    duplicate = ExpectedResult("mismatch", 1, duplicate_keys_min=1)
    assert matches({"status": "mismatch", "duplicate_keys": 2}, duplicate) == (True, None)

    volume = ExpectedResult("clean", 0, min_chunks=2)
    assert matches({"status": "clean", "chunks": 2}, volume) == (True, None)
