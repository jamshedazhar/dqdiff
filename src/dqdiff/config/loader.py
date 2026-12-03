from pathlib import Path

import yaml
from pydantic import ValidationError

from dqdiff.config.models import MappingConfig
from dqdiff.config.validation import validate_mapping
from dqdiff.errors import MappingValidationError


def _apply_defaults(raw: dict) -> dict:
    defaults = raw.get("defaults") or {}
    default_source = defaults.get("source")
    for table in raw.get("tables") or []:
        if not isinstance(table, dict):
            continue
        if default_source and "source" not in table:
            destination = table.get("destination") or {}
            if destination.get("query") is not None:
                raise MappingValidationError(
                    f"table {table.get('name')!r} needs an explicit source for a query destination"
                )
            if destination.get("table") is None:
                raise MappingValidationError(
                    f"table {table.get('name')!r} needs an explicit source"
                )
            table["source"] = {
                "connection": default_source,
                "table": destination["table"],
            }
            if destination.get("database") is not None:
                table["source"]["database"] = destination["database"]
        if "mode" not in table and "mode" in defaults:
            table["mode"] = defaults["mode"]
        if defaults.get("compare"):
            table["compare"] = {**defaults["compare"], **(table.get("compare") or {})}
    return raw


def load_mapping(
    path: Path,
    known_connector_types: set[str] | None = None,
) -> MappingConfig:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise MappingValidationError(f"cannot read mapping file: {path}") from exc
    except yaml.YAMLError as exc:
        raise MappingValidationError(f"invalid YAML in {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise MappingValidationError("mapping file must contain a YAML object")

    raw = _apply_defaults(raw)
    try:
        config = MappingConfig.model_validate(raw)
    except ValidationError as exc:
        raise MappingValidationError(str(exc)) from exc

    validate_mapping(config, known_connector_types)
    return config
