from pathlib import Path

import pyarrow as pa

from dqdiff.config.models import RuntimeConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.fake import FakeConnector
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.engine.fingerprint import FingerprintEngine
from dqdiff.planner.chunks import Chunk
from dqdiff.queries.generator import QueryGenerator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.staging import StagingArea


def test_equal_segments_still_detect_duplicate_keys(tmp_path: Path):
    rows = {"id": [1, 1], "name": ["a", "b"]}
    left = FakeConnector({"t": pa.table(rows)})
    right = FakeConnector({"t": pa.table(rows)})
    session = DuckDBSession(RuntimeConfig(temp_dir=tmp_path / "temp"))
    staging = StagingArea(session, tmp_path / "stage", "0123456789abcdef0123456789abcdef")
    engine = FingerprintEngine(QueryGenerator(), staging, session)
    try:
        result = engine.run(
            SourceRef(connection="f", table="t"),
            left,
            SourceRef(connection="f", table="t"),
            right,
            [ColumnInfo("id", "INTEGER"), ColumnInfo("name", "VARCHAR")],
            ["id"],
            Chunk("c1", ()),
            DuckDBDialect(),
            "md5",
        )
    finally:
        session.close()

    assert result.status == "mismatch"
    assert result.duplicate_keys > 0
