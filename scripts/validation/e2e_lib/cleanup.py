from collections.abc import Callable

from e2e_lib.benchmark import CleanupStat


class CleanupStack:
    def __init__(self) -> None:
        self._actions: list[tuple[str, Callable[[], None]]] = []

    def push(self, resource: str, action: Callable[[], None]) -> None:
        self._actions.append((resource, action))

    def run(self) -> list[CleanupStat]:
        stats = []
        for resource, action in self._actions:
            last_error: Exception | None = None
            for _ in range(2):
                try:
                    action()
                except Exception as exc:
                    last_error = exc
                else:
                    stats.append(CleanupStat(resource, "cleanup", "ok"))
                    break
            else:
                stats.append(CleanupStat(resource, "cleanup", "failed", str(last_error)))
        return stats
