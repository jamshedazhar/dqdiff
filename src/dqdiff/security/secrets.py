import os
import re
from collections.abc import Iterable, Mapping

from dqdiff.config.models import ConnectionConfig
from dqdiff.errors import SecretResolutionError


def env_name(value: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", value.upper()).strip("_")


class SecretResolver:
    def __init__(self, env: Mapping[str, str] | None = None) -> None:
        self._env = env if env is not None else os.environ

    def resolve(
        self,
        name: str,
        connection: ConnectionConfig,
        required: Iterable[str] = (),
    ) -> dict[str, str]:
        prefix = f"DQDIFF_{env_name(name)}_"
        resolved = {
            key: str(value) for key, value in connection.options.items() if value is not None
        }
        for key, value in self._env.items():
            if key.startswith(prefix) and value:
                resolved[key[len(prefix) :].lower()] = value

        missing = [key for key in required if not resolved.get(key)]
        if missing:
            raise SecretResolutionError(
                f"connection {name!r} is missing secrets: {', '.join(missing)}"
            )
        return resolved

    def resolve_all(self, connections: Mapping[str, ConnectionConfig]) -> dict[str, dict[str, str]]:
        return {name: self.resolve(name, connection) for name, connection in connections.items()}
