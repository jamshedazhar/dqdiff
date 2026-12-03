import re
import shutil
import time
from pathlib import Path

RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
SIZE_RE = re.compile(r"^(\d+)\s*(B|KB|MB|GB|TB)?$", re.IGNORECASE)
SIZE_UNITS = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}


def safe_run_id(value: str) -> str:
    if not isinstance(value, str) or not RUN_ID_RE.fullmatch(value):
        raise ValueError(
            "run_id must be 1-64 characters of letters, digits, underscores, or hyphens"
        )
    return value


def parse_size(value: str) -> int:
    match = SIZE_RE.fullmatch(value.strip())
    if match is None:
        raise ValueError(f"invalid size: {value!r}")
    return int(match.group(1)) * SIZE_UNITS[(match.group(2) or "B").upper()]


def sweep_staging(
    temp_dir: Path,
    keep_run_id: str | None = None,
    min_age_seconds: float = 3600,
) -> list[Path]:
    parent = Path(temp_dir) / "staging"
    if not parent.exists():
        return []
    now = time.time()
    removed = []
    for entry in parent.iterdir():
        if not entry.is_dir() or RUN_ID_RE.fullmatch(entry.name) is None:
            continue
        if keep_run_id is not None and entry.name == keep_run_id:
            continue
        if now - entry.stat().st_mtime < min_age_seconds:
            continue
        if entry.is_symlink():
            entry.unlink()
        else:
            shutil.rmtree(entry)
        removed.append(entry)
    return removed


def staging_root(temp_dir: Path, run_id: str) -> Path:
    run_id = safe_run_id(run_id)
    root = Path(temp_dir) / "staging" / run_id
    staging_parent = (Path(temp_dir) / "staging").resolve()
    resolved = root.resolve()
    if resolved.parent != staging_parent:
        raise ValueError(f"run staging path escapes the staging root: {root}")
    return root
