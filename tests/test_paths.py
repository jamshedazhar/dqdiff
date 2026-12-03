from pathlib import Path

import pytest

from dqdiff.runtime.paths import safe_run_id, staging_root


def test_safe_run_id_accepts_expected_values():
    assert safe_run_id("run-123_abc") == "run-123_abc"


@pytest.mark.parametrize(
    "value",
    ["", ".", "..", "../victim", "..\\victim", "/etc/passwd", "C:\\temp\\x", "a/b", "a\\b"],
)
def test_safe_run_id_rejects_paths(value):
    with pytest.raises(ValueError):
        safe_run_id(value)


def test_staging_root_is_contained(tmp_path: Path):
    root = staging_root(tmp_path, "run-1")

    assert root == tmp_path / "staging" / "run-1"
    assert tmp_path.resolve() in root.resolve().parents


def test_staging_root_rejects_escape(tmp_path: Path):
    with pytest.raises(ValueError):
        staging_root(tmp_path, "../outside")
