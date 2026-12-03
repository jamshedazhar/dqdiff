from pathlib import Path

import yaml
from pydantic import ValidationError

from dqdiff.config.models import MappingConfig
from dqdiff.config.validation import validate_mapping
from dqdiff.errors import MappingValidationError


def _apply_defaults(raw: dict) -> dict:
    defaults = raw.get("defaults") or {}
    if not isinstance(defaults, dict):
        raise MappingValidationError("defaults must be a mapping")
    default_source = defaults.get("source")
    if default_source is not None and not isinstance(default_source, str):
        raise MappingValidationError("defaults.source must be a connection name")
    tables = raw.get("tables") or []
    if not isinstance(tables, list):
        raise MappingValidationError("tables must be a list")
    for table in tables:
        if not isinstance(table, dict):
            raise MappingValidationError("each table mapping must be a mapping")
        if default_source and "source" not in table:
            destination = table.get("destination") or {}
            if not isinstance(destination, dict):
                raise MappingValidationError(
                    f"table {table.get('name')!r} destination must be a mapping"
                )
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
            if not isinstance(defaults["compare"], dict):
                raise MappingValidationError("defaults.compare must be a mapping")
            table_compare = table.get("compare") or {}
            if not isinstance(table_compare, dict):
                raise MappingValidationError(
                    f"table {table.get('name')!r} compare must be a mapping"
                )
            table["compare"] = {**defaults["compare"], **table_compare}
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
        messages = []
        for error in exc.errors():
            location = ".".join(str(part) for part in error["loc"])
            messages.append(f"{location}: {error['msg']}")
        raise MappingValidationError("; ".join(messages)) from exc

    validate_mapping(config, known_connector_types)
    return config
