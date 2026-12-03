from collections.abc import Callable

from dqdiff.dialects.base import Dialect

DialectFactory = Callable[[], Dialect]


class DialectRegistry:
    def __init__(self) -> None:
        self._factories: dict[str, DialectFactory] = {}

    def register(self, name: str, factory: DialectFactory) -> None:
        self._factories[name] = factory

    def get(self, name: str) -> Dialect:
        try:
            factory = self._factories[name]
        except KeyError as exc:
            raise KeyError(f"unknown dialect: {name}") from exc
        return factory()

    def load_entry_points(self) -> None:
        from importlib.metadata import entry_points

        for entry in entry_points(group="dqdiff.dialects"):
            try:
                dialect_class = entry.load()
            except Exception:
                continue
            self.register(entry.name, dialect_class)
