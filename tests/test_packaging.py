import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent


def pyproject() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def test_project_metadata_is_publishable():
    project = pyproject()["project"]

    assert project["name"] == "dqdiff"
    assert project["readme"] == "README.md"
    assert project["license"] == "Apache-2.0"
    assert project["requires-python"] == ">=3.12,<3.14"
    assert "Programming Language :: Python :: 3.11" not in project["classifiers"]
    assert "Programming Language :: Python :: 3.12" in project["classifiers"]
    assert (ROOT / "LICENSE").exists()


def test_all_connectors_have_entry_points_and_extras():
    project = pyproject()["project"]
    connectors = project["entry-points"]["dqdiff.connectors"]

    assert set(connectors) == {
        "glue_hive",
        "glue_iceberg",
        "maxcompute",
        "paimon",
        "mssql",
        "oracle",
        "postgres",
        "mysql",
    }
    assert "all" in project["optional-dependencies"]
    extras = {"glue_hive": "glue", "glue_iceberg": "iceberg"}
    for name in connectors:
        assert extras.get(name, name) in project["optional-dependencies"]
