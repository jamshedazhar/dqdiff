class DqdiffError(Exception):
    """Base error for dqdiff."""


class MappingValidationError(DqdiffError):
    """The mapping or connection file is invalid."""


class SecretResolutionError(DqdiffError):
    """A required secret could not be resolved."""


class ConnectorNotInstalledError(DqdiffError):
    """A connector's optional dependency is not installed."""


class UnsupportedTypeError(DqdiffError):
    """A source type cannot be compared in v1."""


class ChunkPlanningError(DqdiffError):
    """No safe chunking strategy exists for a table."""


class MemoryBudgetExceeded(DqdiffError):
    """The process exceeded the configured memory budget."""


class QuerySafetyError(DqdiffError):
    """A query is not a single read-only SELECT."""


class CleanupError(DqdiffError):
    """A temporary or staging path could not be removed."""
