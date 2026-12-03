from collections.abc import Callable

import psutil

from dqdiff.errors import MemoryBudgetExceeded


class MemoryGuard:
    def __init__(
        self,
        rss_reader: Callable[[], int],
        limit_percent: float,
        total_bytes: int | None = None,
    ) -> None:
        total = total_bytes if total_bytes is not None else psutil.virtual_memory().total
        self.rss_reader = rss_reader
        self.limit_bytes = int(total * limit_percent / 100)

    def check(self) -> None:
        rss = self.rss_reader()
        if rss > self.limit_bytes:
            raise MemoryBudgetExceeded(f"process RSS {rss} exceeds budget {self.limit_bytes} bytes")
