from pathlib import Path

import yaml
from pydantic import ValidationError

from dqdiff.config.models import MappingConfig
from dqdiff.config.validation import validate_mapping
from dqdiff.errors import MappingValidationError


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

    try:
        config = MappingConfig.model_validate(raw)
    except ValidationError as exc:
        raise MappingValidationError(str(exc)) from exc

    validate_mapping(config, known_connector_types)
    return config
