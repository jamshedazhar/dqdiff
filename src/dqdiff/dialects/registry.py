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
