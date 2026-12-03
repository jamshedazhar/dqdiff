import io
import time
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

import pyarrow as pa
import pyarrow.parquet as pq

from dqdiff.errors import DqdiffError

COMPLETED = "COMPLETED"
FAILED = {"FAILED", "CANCELLED", "CANCELED"}


@dataclass(frozen=True)
class QueryStatus:
    state: str
    download_url: str | None = None
    error: str | None = None


def read_result(source: str | bytes) -> pa.Table:
    data = source if isinstance(source, bytes) else _download(source)
    if data.startswith(b"PAR1"):
        return pq.read_table(io.BytesIO(data))
    if data.startswith(b"ARROW1"):
        return pa.ipc.open_file(io.BytesIO(data)).read_all()
    return pa.ipc.open_stream(io.BytesIO(data)).read_all()


def _download(url: str) -> bytes:
    if not url.startswith("https://"):
        if url.startswith("http://"):
            raise DqdiffError("DLF result URL must use HTTPS")
        url = "https://" + url
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


class PaimonSubmitQueryExecutor:
    def __init__(
        self,
        submit: Callable[[str], str],
        status: Callable[[str], QueryStatus],
        read: Callable[[str], pa.Table] = read_result,
        sleep: Callable[[float], None] = time.sleep,
        timeout: float = 900.0,
        interval: float = 2.0,
        limit: int = 10_000,
    ) -> None:
        self._submit = submit
        self._status = status
        self._read = read
        self._sleep = sleep
        self.timeout = timeout
        self.interval = interval
        self.limit = limit

    def execute(self, sql: str) -> pa.Table:
        query_id = self._submit(sql)
        deadline = time.monotonic() + self.timeout
        while True:
            current = self._status(query_id)
            if current.state == COMPLETED:
                if current.download_url is None:
                    raise DqdiffError("DLF query completed without a download URL")
                table = self._read(current.download_url)
                if table.num_rows >= self.limit:
                    raise DqdiffError(
                        f"DLF SubmitQuery result reached the {self.limit}-row limit; "
                        "reduce max_rows_per_chunk, raise submit_query_limit, "
                        "or use query_engine=datafusion"
                    )
                return table
            if current.state in FAILED:
                raise DqdiffError(f"DLF SubmitQuery failed: {current.error or current.state}")
            if time.monotonic() >= deadline:
                raise DqdiffError(f"DLF SubmitQuery {query_id} timed out after {self.timeout:.0f}s")
            self._sleep(self.interval)
