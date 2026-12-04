from pathlib import Path

PLAN_CONFIG = (Path("scripts/validation/e2e_config.yaml")).read_text(encoding="utf-8")


def test_run_id_is_safe_for_cloud_resource_names():
    from e2e_lib.cli import _run_id

    value = _run_id()

    assert all(character.isalnum() or character == "_" for character in value)


def test_usage_errors_return_config_exit_code(capsys):
    from e2e_lib.cli import main

    code = main(["--config", "missing.yaml", "--unknown-option"])

    assert code == 3
    assert "usage:" in capsys.readouterr().err


def test_dataset_filter_always_includes_edge(tmp_path, monkeypatch):
    from e2e_lib.cli import main

    config = tmp_path / "e2e.yaml"
    config.write_text(
        PLAN_CONFIG.replace("artifacts: .dqdiff-e2e", f"artifacts: {tmp_path}/.dqdiff-e2e"),
        encoding="utf-8",
    )
    monkeypatch.setenv("DQDIFF_GLUE_BUCKET", "bucket")
    monkeypatch.setenv("DQDIFF_PAIMON_CATALOG", "catalog")
    monkeypatch.setenv("DQDIFF_MAXCOMPUTE_PROJECT", "project")

    code = main(["--config", str(config), "--plan", "--dataset", "tpch", "--quick"])

    assert code == 0
    names = {path.name for path in (tmp_path / ".dqdiff-e2e" / "runs").glob("*/mappings/*.yaml")}
    assert any("types_clean" in name for name in names)
    assert any("orders_clean" in name for name in names)


def test_default_plan_skips_volume_cases(tmp_path, monkeypatch):
    from e2e_lib.cli import main

    config = tmp_path / "e2e.yaml"
    config.write_text(
        PLAN_CONFIG.replace("artifacts: .dqdiff-e2e", f"artifacts: {tmp_path}/.dqdiff-e2e"),
        encoding="utf-8",
    )
    monkeypatch.setenv("DQDIFF_GLUE_BUCKET", "bucket")
    monkeypatch.setenv("DQDIFF_PAIMON_CATALOG", "catalog")
    monkeypatch.setenv("DQDIFF_MAXCOMPUTE_PROJECT", "project")

    code = main(["--config", str(config), "--plan", "--pair", "hive_to_paimon"])

    assert code == 0
    names = {path.name for path in (tmp_path / ".dqdiff-e2e" / "runs").glob("*/mappings/*.yaml")}
    assert any("orders_clean" in name for name in names)
    assert any("types_clean" in name for name in names)
    assert not any("lineitem_volume" in name or "trips_volume" in name for name in names)


def test_volume_flag_includes_volume_cases(tmp_path, monkeypatch):
    from e2e_lib.cli import main

    config = tmp_path / "e2e.yaml"
    config.write_text(
        PLAN_CONFIG.replace("artifacts: .dqdiff-e2e", f"artifacts: {tmp_path}/.dqdiff-e2e"),
        encoding="utf-8",
    )
    monkeypatch.setenv("DQDIFF_GLUE_BUCKET", "bucket")
    monkeypatch.setenv("DQDIFF_PAIMON_CATALOG", "catalog")
    monkeypatch.setenv("DQDIFF_MAXCOMPUTE_PROJECT", "project")

    code = main(["--config", str(config), "--plan", "--pair", "hive_to_paimon", "--volume"])

    assert code == 0
    names = {path.name for path in (tmp_path / ".dqdiff-e2e" / "runs").glob("*/mappings/*.yaml")}
    assert any("lineitem_volume" in name for name in names)
    assert any("trips_volume" in name for name in names)


def test_plan_writes_mappings_without_cloud_calls(tmp_path, monkeypatch):
    from e2e_lib.cli import main

    config = tmp_path / "e2e.yaml"
    config.write_text(
        PLAN_CONFIG.replace("artifacts: .dqdiff-e2e", f"artifacts: {tmp_path}/.dqdiff-e2e"),
        encoding="utf-8",
    )
    monkeypatch.setenv("DQDIFF_GLUE_BUCKET", "bucket")
    monkeypatch.setenv("DQDIFF_PAIMON_CATALOG", "catalog")
    monkeypatch.setenv("DQDIFF_MAXCOMPUTE_PROJECT", "project")
    monkeypatch.setattr("e2e_lib.cli.AwsSeeder", lambda *a, **k: (_ for _ in ()).throw(AssertionError("cloud call")))
    monkeypatch.setattr("e2e_lib.cli.PaimonSeeder", lambda *a, **k: (_ for _ in ()).throw(AssertionError("cloud call")))

    code = main(["--config", str(config), "--plan", "--dataset", "tpch", "--quick"])

    assert code == 0
    assert list((tmp_path / ".dqdiff-e2e" / "runs").glob("*/mappings/*.yaml"))
