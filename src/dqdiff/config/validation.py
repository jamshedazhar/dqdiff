from dqdiff.config.models import (
    CONNECTOR_ALIASES,
    CONNECTOR_TYPES,
    MappingConfig,
)
from dqdiff.errors import MappingValidationError
from dqdiff.security.query import validate_predicate, validate_read_query


def connector_type(value: str) -> str:
    return CONNECTOR_ALIASES.get(value, value)


def validate_mapping(
    config: MappingConfig,
    known_connector_types: set[str] | None = None,
) -> None:
    known = known_connector_types or set(CONNECTOR_TYPES)
    seen: set[str] = set()

    for table in config.tables:
        if table.name in seen:
            raise MappingValidationError(f"duplicate table mapping: {table.name}")
        seen.add(table.name)

        for side_name, ref in (("source", table.source), ("destination", table.destination)):
            connection = config.connections.get(ref.connection)
            if connection is None:
                raise MappingValidationError(
                    f"table {table.name!r} {side_name} references unknown connection "
                    f"{ref.connection!r}"
                )
            if connector_type(connection.type) not in known:
                raise MappingValidationError(
                    f"connection {ref.connection!r} has unknown connector type {connection.type!r}"
                )
            if ref.query is not None:
                validate_read_query(ref.query, single_chunk=table.single_chunk)
            if ref.where is not None:
                validate_predicate(ref.where, f"table {table.name!r} {side_name} where")

    runtime = config.runtime
    if runtime.rss_guard_percent < 50 or runtime.rss_guard_percent > 90:
        raise MappingValidationError("rss_guard_percent must be between 50 and 90")
    if runtime.duckdb_memory_limit.endswith("%"):
        try:
            percent = int(runtime.duckdb_memory_limit[:-1])
        except ValueError as exc:
            raise MappingValidationError("duckdb_memory_limit must be a size or percent") from exc
        if not 1 <= percent <= 50:
            raise MappingValidationError("duckdb_memory_limit percent must be between 1 and 50")
    if runtime.threads < 1:
        raise MappingValidationError("threads must be positive")
    if runtime.max_rows_per_chunk < 1:
        raise MappingValidationError("max_rows_per_chunk must be positive")
    if runtime.hash_version < 1:
        raise MappingValidationError("hash_version must be positive")
