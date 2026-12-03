from collections.abc import Callable

from dqdiff.config.models import CONNECTOR_ALIASES, ConnectionConfig
from dqdiff.connectors.base import Connector
from dqdiff.errors import ConnectorNotInstalledError

ConnectorFactory = Callable[[ConnectionConfig, dict[str, str]], Connector]


class ConnectorRegistry:
    def __init__(self) -> None:
        self._factories: dict[str, ConnectorFactory] = {}

    def register(self, connector_type: str, factory: ConnectorFactory) -> None:
        self._factories[connector_type] = factory

    def registered_types(self) -> set[str]:
        return set(self._factories)

    def create(self, connection: ConnectionConfig, secrets: dict[str, str]) -> Connector:
        connector_type = CONNECTOR_ALIASES.get(connection.type, connection.type)
        try:
            factory = self._factories[connector_type]
        except KeyError as exc:
            raise KeyError(f"unknown connector type: {connection.type}") from exc
        return factory(connection, secrets)

    def open(self, connection: ConnectionConfig, secrets: dict[str, str]) -> Connector:
        connector = self.create(connection, secrets)
        try:
            connector.connect()
        except ImportError as exc:
            extra = CONNECTOR_ALIASES.get(connection.type, connection.type)
            raise ConnectorNotInstalledError(
                f'connector {connection.type!r} is not installed; pip install "dqdiff[{extra}]"'
            ) from exc
        return connector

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
