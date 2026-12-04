from pathlib import Path

PLAN_CONFIG = (Path("scripts/validation/e2e_config.yaml")).read_text(encoding="utf-8")


def test_run_id_is_safe_for_cloud_resource_names():
    from e2e_lib.cli import _run_id

    value = _run_id()

    assert all(character.isalnum() or character == "_" for character in value)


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
