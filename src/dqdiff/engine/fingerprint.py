from dataclasses import dataclass

import pyarrow as pa

from dqdiff.config.models import SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector
from dqdiff.dialects.base import Dialect
from dqdiff.errors import DqdiffError
from dqdiff.planner.chunks import Chunk
from dqdiff.queries.generator import QueryGenerator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.memory_guard import MemoryGuard
from dqdiff.runtime.staging import StagingArea


@dataclass(frozen=True)
class ChunkFingerprint:
    status: str
    left_count: int
    right_count: int
    identical: int = 0
    different: int = 0
    left_only: int = 0
    right_only: int = 0
    different_keys: pa.Table | None = None
    different_keys_truncated: bool = False
    duplicate_keys: int = 0
    keyless: bool = False


def _segment(connector: Connector, sql: str) -> tuple[int, int, object] | None:
    rows = connector.execute_arrow(sql).read_all().to_pylist()
    if not rows:
        return None
    row = rows[0]
    return int(row["row_count"]), int(row["distinct_keys"]), row["row_checksum"]


def _duplicates(connection, view: str) -> int:
    row = connection.execute(
        f'SELECT count(*) AS n, count(DISTINCT __key) AS keys FROM "{view}"'
    ).fetchall()[0]
    return int(row[0] - row[1])


class FingerprintEngine:
    def __init__(
        self,
        generator: QueryGenerator,
        staging: StagingArea,
        session: DuckDBSession,
        guard: MemoryGuard | None = None,
        segment_prepass: bool = True,
        max_different_keys: int = 100_000,
    ) -> None:
        self.generator = generator
        self.staging = staging
        self.session = session
        self.guard = guard
        self.segment_prepass = segment_prepass
        self.max_different_keys = max_different_keys

    def run(
        self,
        source: SourceRef,
        source_connector: Connector,
        destination: SourceRef,
        destination_connector: Connector,
        columns: list[ColumnInfo],
        key: list[str] | None,
        chunk: Chunk,
        dialect: Dialect,
        algorithm: str,
        destination_dialect: Dialect | None = None,
        destination_columns: list[ColumnInfo] | None = None,
        exact: bool = False,
    ) -> ChunkFingerprint:
        keyed = key is not None
        destination_dialect = destination_dialect or dialect
        destination_columns = destination_columns or columns
        left_sql = self.generator.fingerprint_sql(
            source,
            dialect,
            columns,
            key,
            chunk,
            algorithm,
            catalog=source_connector.catalog_prefix,
        )
        right_sql = self.generator.fingerprint_sql(
            destination,
            destination_dialect,
            destination_columns,
            key,
            chunk,
            algorithm,
            catalog=destination_connector.catalog_prefix,
        )

        if self.guard:
            self.guard.check()

        left_segment = self.generator.segment_checksum_sql(left_sql, dialect, keyed=keyed)
        right_segment = self.generator.segment_checksum_sql(
            right_sql, destination_dialect, keyed=keyed
        )
        if self.segment_prepass and not exact and left_segment and right_segment:
            left = _segment(source_connector, left_segment)
            right = _segment(destination_connector, right_segment)
            if left is not None and left == right and left[0] == left[1] and right[0] == right[1]:
                return ChunkFingerprint(
                    "clean", left[0], right[0], identical=left[0], keyless=not keyed
                )

        paths: list = []
        views: list[str] = []
        connection = self.session.connection
        try:
            paths.append(
                self.staging.write_reader(
                    "left_keys",
                    source_connector.execute_arrow(left_sql),
                    guard=self.guard,
                )
            )
            paths.append(
                self.staging.write_reader(
                    "right_keys",
                    destination_connector.execute_arrow(right_sql),
                    guard=self.guard,
                )
            )
            for name, path in zip(("fp_left", "fp_right"), paths, strict=True):
                source = self.staging.view_sql(path)
                connection.execute(f'CREATE OR REPLACE VIEW "{name}" AS SELECT * FROM {source}')
                views.append(name)

            left_count = connection.execute('SELECT count(*) FROM "fp_left"').fetchall()[0][0]
            right_count = connection.execute('SELECT count(*) FROM "fp_right"').fetchall()[0][0]

            if keyed:
                duplicate_keys = _duplicates(connection, "fp_left") + _duplicates(
                    connection, "fp_right"
                )
                if duplicate_keys:
                    return ChunkFingerprint(
                        "mismatch",
                        left_count,
                        right_count,
                        duplicate_keys=duplicate_keys,
                    )
                compare = self.generator.keyed_compare_sql("fp_left", "fp_right", key or ())
                rows = connection.execute(
                    f"SELECT __status, count(*) AS n FROM ({compare}) AS c GROUP BY __status"
                ).fetchall()
                counts = {status: int(count) for status, count in rows}
                different = counts.get("different", 0)
                raw_keys = ", ".join(f'"{column}"' for column in key or ())
                different_keys = None
                truncated = False
                if exact:
                    key_count = connection.execute(
                        "SELECT count(*) FROM ("
                        "SELECT __key FROM fp_left UNION SELECT __key FROM fp_right)"
                    ).fetchall()[0][0]
                    if key_count > self.max_different_keys:
                        raise DqdiffError(
                            f"exact drilldown needs {key_count} keys, above the "
                            f"{self.max_different_keys}-key safety cap"
                        )
                    different_keys = connection.sql(
                        f"SELECT __key, {raw_keys} FROM fp_left "
                        f"UNION SELECT __key, {raw_keys} FROM fp_right"
                    ).to_arrow_table()
                elif different:
                    different_keys = connection.sql(
                        f"SELECT __key, {raw_keys} FROM ({compare}) AS c "
                        f"WHERE __status = 'different' LIMIT {self.max_different_keys + 1}"
                    ).to_arrow_table()
                    truncated = different_keys.num_rows > self.max_different_keys
                    if truncated:
                        different_keys = different_keys.slice(0, self.max_different_keys)
                status = (
                    "mismatch"
                    if different or counts.get("left_only") or counts.get("right_only")
                    else "clean"
                )
                return ChunkFingerprint(
                    status,
                    left_count,
                    right_count,
                    identical=counts.get("identical", 0),
                    different=different,
                    left_only=counts.get("left_only", 0),
                    right_only=counts.get("right_only", 0),
                    different_keys=different_keys,
                    different_keys_truncated=truncated,
                )

            compare = self.generator.keyless_compare_sql("fp_left", "fp_right")
            rows = connection.sql(f"SELECT * FROM ({compare}) AS c").to_arrow_table().to_pylist()
            left_only = sum(row["left_count"] for row in rows if not row["right_count"])
            right_only = sum(row["right_count"] for row in rows if not row["left_count"])
            different = sum(
                max(row["left_count"], row["right_count"])
                for row in rows
                if row["left_count"] and row["right_count"]
            )
            return ChunkFingerprint(
                "mismatch" if rows else "clean",
                left_count,
                right_count,
                different=different,
                left_only=left_only,
                right_only=right_only,
                keyless=True,
            )
        finally:
            for name in views:
                connection.execute(f'DROP VIEW IF EXISTS "{name}"')
            for path in paths:
                self.staging.delete(path)
