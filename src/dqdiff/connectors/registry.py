from collections.abc import Callable

from dqdiff.config.models import ConnectionConfig
from dqdiff.connectors.base import Connector

ConnectorFactory = Callable[[ConnectionConfig, dict[str, str]], Connector]


class ConnectorRegistry:
    def __init__(self) -> None:
        self._factories: dict[str, ConnectorFactory] = {}

    def register(self, connector_type: str, factory: ConnectorFactory) -> None:
        self._factories[connector_type] = factory

    def create(self, connection: ConnectionConfig, secrets: dict[str, str]) -> Connector:
        try:
            factory = self._factories[connection.type]
        except KeyError as exc:
            raise KeyError(f"unknown connector type: {connection.type}") from exc
        return factory(connection, secrets)

    def load_entry_points(self) -> None:
        from importlib.metadata import entry_points

        for entry in entry_points(group="dqdiff.connectors"):
            try:
                connector_class = entry.load()
            except Exception:
                continue
            self.register(
                entry.name,
                lambda connection, secrets, cls=connector_class: cls(connection, secrets),
            )
