import hashlib
import json
from dataclasses import dataclass, replace

from dqdiff.config.models import TableMapping
from dqdiff.errors import MappingValidationError
from dqdiff.schema.normalize import LogicalColumn, aligned_decimal_types


@dataclass(frozen=True)
class ColumnPlan:
    name: str
    source: LogicalColumn
    destination: LogicalColumn


def compared_names(table: TableMapping, source_columns: list[LogicalColumn]) -> frozenset[str]:
    key = set(table.key or ())
    excluded = set(table.exclude_columns) | set(table.compare.ignore)
    if table.compare.columns:
        return frozenset(set(table.compare.columns) - excluded - key)
    return frozenset({column.name for column in source_columns} - key - excluded)


def schema_hash(
    table: TableMapping,
    source_columns: list[LogicalColumn],
    destination_columns: list[LogicalColumn],
    hash_version: int,
) -> str:
    payload = {
        "source": [
            [column.name, column.type_name, column.nullable, column.physical]
            for column in source_columns
        ],
        "destination": [
            [column.name, column.type_name, column.nullable, column.physical]
            for column in destination_columns
        ],
        "key": list(table.key or ()),
        "exclude": sorted(table.exclude_columns),
        "compare": table.compare.model_dump(mode="json"),
        "hash_version": hash_version,
    }
    encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.md5(encoded).hexdigest()


def _aligned_column(
    name: str,
    source: LogicalColumn,
    destination: LogicalColumn,
) -> ColumnPlan:
    aligned = aligned_decimal_types(source.type_name, destination.type_name)
    if aligned is None:
        return ColumnPlan(name, source, destination)
    source_type, destination_type = aligned
    return ColumnPlan(
        name,
        replace(source, type_name=source_type),
        replace(destination, type_name=destination_type),
    )


@dataclass(frozen=True)
class ComparisonPlan:
    key: tuple[str, ...]
    excluded: frozenset[str]
    compared: frozenset[str]
    columns: tuple[ColumnPlan, ...]
    source_active: tuple[LogicalColumn, ...]
    destination_active: tuple[LogicalColumn, ...]
    source_drill: tuple[LogicalColumn, ...]
    destination_drill: tuple[LogicalColumn, ...]

    @classmethod
    def build(
        cls,
        table: TableMapping,
        source_columns: list[LogicalColumn],
        destination_columns: list[LogicalColumn],
        allow_missing: bool = False,
    ) -> "ComparisonPlan":
        key = tuple(table.key or ())
        excluded = frozenset(table.exclude_columns) | frozenset(table.compare.ignore)
        if table.compare.columns:
            compared = frozenset(table.compare.columns) - excluded - set(key)
        else:
            compared = frozenset(column.name for column in source_columns) - set(key) - excluded

        active = compared | set(key)
        source_by_name = {column.name: column for column in source_columns}
        destination_by_name = {column.name: column for column in destination_columns}
        if len(source_by_name) != len(source_columns):
            raise MappingValidationError(
                f"table {table.name!r} has duplicate logical source columns"
            )
        if len(destination_by_name) != len(destination_columns):
            raise MappingValidationError(
                f"table {table.name!r} has duplicate logical destination columns"
            )
        missing_source = sorted(active - source_by_name.keys())
        missing_destination = sorted(active - destination_by_name.keys())
        missing_keys = sorted(set(key) - (source_by_name.keys() & destination_by_name.keys()))
        if missing_keys:
            raise MappingValidationError(
                f"table {table.name!r} is missing key columns: {missing_keys}"
            )
        if (missing_source or missing_destination) and not allow_missing:
            raise MappingValidationError(
                f"table {table.name!r} is missing compared columns: "
                f"source={missing_source}, destination={missing_destination}"
            )
        active &= source_by_name.keys() & destination_by_name.keys()
        compared &= active

        names = tuple(sorted(active))
        columns = tuple(
            _aligned_column(name, source_by_name[name], destination_by_name[name]) for name in names
        )
        source_active = tuple(column.source for column in columns)
        destination_active = tuple(column.destination for column in columns)

        drill_names = active | set(table.compare.context)
        source_drill = tuple(
            source_by_name[name] for name in sorted(drill_names) if name in source_by_name
        )
        destination_drill = tuple(
            destination_by_name[name] for name in sorted(drill_names) if name in destination_by_name
        )
        return cls(
            key=key,
            excluded=excluded,
            compared=compared,
            columns=columns,
            source_active=source_active,
            destination_active=destination_active,
            source_drill=source_drill,
            destination_drill=destination_drill,
        )
