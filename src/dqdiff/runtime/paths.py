import re
from pathlib import Path

RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


def safe_run_id(value: str) -> str:
    if not isinstance(value, str) or not RUN_ID_RE.fullmatch(value):
        raise ValueError(
            "run_id must be 1-64 characters of letters, digits, underscores, or hyphens"
        )
    return value


def staging_root(temp_dir: Path, run_id: str) -> Path:
    run_id = safe_run_id(run_id)
    root = Path(temp_dir) / "staging" / run_id
    staging_parent = (Path(temp_dir) / "staging").resolve()
    resolved = root.resolve()
    if resolved.parent != staging_parent:
        raise ValueError(f"run staging path escapes the staging root: {root}")
    return root
