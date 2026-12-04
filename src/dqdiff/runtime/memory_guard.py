from collections.abc import Callable, Iterator

import psutil
import pyarrow as pa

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
        self.peak_rss_bytes = 0

    def check(self) -> None:
        rss = self.rss_reader()
        self.peak_rss_bytes = max(self.peak_rss_bytes, rss)
        if rss > self.limit_bytes:
            raise MemoryBudgetExceeded(f"process RSS {rss} exceeds budget {self.limit_bytes} bytes")


def guard_reader(
    reader: pa.RecordBatchReader,
    guard: MemoryGuard | None,
) -> pa.RecordBatchReader:
    if guard is None:
        return reader
    schema = reader.schema

    def batches() -> Iterator[pa.RecordBatch]:
        for batch in reader:
            guard.check()
            yield batch

    return pa.RecordBatchReader.from_batches(schema, batches())
