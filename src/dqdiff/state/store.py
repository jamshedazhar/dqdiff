from dataclasses import dataclass
from pathlib import Path

import duckdb

TERMINAL = {"clean", "done", "skipped", "mismatch", "schema_mismatch", "error_budget"}
IN_PROGRESS = {"schema_checked", "planned", "keyhash", "drilldown", "diffed"}


@dataclass(frozen=True)
class RunSummary:
    run_id: str
    status: str
    tables: int
    mismatch_tables: int
    left_count: int
    right_count: int
    different: int
    left_only: int
    right_only: int


class StateStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = duckdb.connect(str(path))
        self._init_schema()

    @property
    def connection(self) -> duckdb.DuckDBPyConnection:
        return self._conn

    def _init_schema(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS runs(
                run_id VARCHAR PRIMARY KEY,
                config_hash VARCHAR NOT NULL,
                hash_function VARCHAR NOT NULL,
                hash_version INTEGER NOT NULL,
                started_at TIMESTAMP NOT NULL,
                finished_at TIMESTAMP,
                status VARCHAR NOT NULL
            );

            CREATE TABLE IF NOT EXISTS table_runs(
                run_id VARCHAR NOT NULL,
                table_name VARCHAR NOT NULL,
                mode VARCHAR NOT NULL,
                schema_hash VARCHAR,
                schema_status VARCHAR NOT NULL DEFAULT 'pending',
                status VARCHAR NOT NULL DEFAULT 'pending',
                error VARCHAR,
                PRIMARY KEY(run_id, table_name)
            );

            CREATE TABLE IF NOT EXISTS chunks(
                run_id VARCHAR NOT NULL,
                table_name VARCHAR NOT NULL,
                chunk_id VARCHAR NOT NULL,
                predicate_hash VARCHAR,
                estimated_rows BIGINT,
                status VARCHAR NOT NULL,
                left_count BIGINT NOT NULL DEFAULT 0,
                right_count BIGINT NOT NULL DEFAULT 0,
                identical BIGINT NOT NULL DEFAULT 0,
                different BIGINT NOT NULL DEFAULT 0,
                left_only BIGINT NOT NULL DEFAULT 0,
                right_only BIGINT NOT NULL DEFAULT 0,
                duplicate_keys BIGINT NOT NULL DEFAULT 0,
                error VARCHAR,
                PRIMARY KEY(run_id, table_name, chunk_id)
            );
            """
        )
        self._conn.execute("ALTER TABLE table_runs ADD COLUMN IF NOT EXISTS schema_hash VARCHAR")
        self._conn.execute("ALTER TABLE chunks ADD COLUMN IF NOT EXISTS identical BIGINT DEFAULT 0")
        self._conn.execute(
            "ALTER TABLE chunks ADD COLUMN IF NOT EXISTS duplicate_keys BIGINT DEFAULT 0"
        )

    def create_run(
        self,
        run_id: str,
        config_hash: str,
        hash_function: str,
        hash_version: int,
    ) -> None:
        self._conn.execute("DELETE FROM chunks WHERE run_id = ?", [run_id])
        self._conn.execute("DELETE FROM table_runs WHERE run_id = ?", [run_id])
        self._conn.execute(
            """
            INSERT OR REPLACE INTO runs
            VALUES (?, ?, ?, ?, now(), NULL, 'running')
            """,
            [run_id, config_hash, hash_function, hash_version],
        )

    def upsert_table(
        self,
        run_id: str,
        table_name: str,
        mode: str,
        schema_hash: str | None = None,
    ) -> None:
        self._conn.execute(
            "INSERT OR IGNORE INTO table_runs(run_id, table_name, mode, schema_hash) "
            "VALUES (?, ?, ?, ?)",
            [run_id, table_name, mode, schema_hash],
        )
        self._conn.execute(
            "UPDATE table_runs SET mode = ?, schema_hash = coalesce(?, schema_hash) "
            "WHERE run_id = ? AND table_name = ?",
            [mode, schema_hash, run_id, table_name],
        )

    def table_info(self, run_id: str, table_name: str) -> tuple[str, str | None] | None:
        row = self._conn.execute(
            "SELECT status, schema_hash FROM table_runs WHERE run_id = ? AND table_name = ?",
            [run_id, table_name],
        ).fetchone()
        return (row[0], row[1]) if row else None

    def invalidate_table(self, run_id: str, table_name: str) -> None:
        self._conn.execute(
            "DELETE FROM chunks WHERE run_id = ? AND table_name = ?",
            [run_id, table_name],
        )
        self._conn.execute(
            "UPDATE table_runs SET status = 'pending', error = NULL "
            "WHERE run_id = ? AND table_name = ?",
            [run_id, table_name],
        )

    def set_table_status(
        self,
        run_id: str,
        table_name: str,
        status: str,
        error: str | None = None,
    ) -> None:
        self._conn.execute(
            "UPDATE table_runs SET status = ?, error = ? WHERE run_id = ? AND table_name = ?",
            [status, error, run_id, table_name],
        )

    def set_chunk_status(
        self,
        run_id: str,
        table_name: str,
        chunk_id: str,
        status: str,
        *,
        counts: dict[str, int] | None = None,
        predicate_hash: str | None = None,
        estimated_rows: int | None = None,
        error: str | None = None,
    ) -> None:
        counts = counts or {}
        self._conn.execute(
            """
            INSERT OR REPLACE INTO chunks(
                run_id, table_name, chunk_id, predicate_hash, estimated_rows, status,
                left_count, right_count, identical, different, left_only, right_only,
                duplicate_keys, error
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                run_id,
                table_name,
                chunk_id,
                predicate_hash,
                estimated_rows,
                status,
                counts.get("left_count", 0),
                counts.get("right_count", 0),
                counts.get("identical", 0),
                counts.get("different", 0),
                counts.get("left_only", 0),
                counts.get("right_only", 0),
                counts.get("duplicate_keys", 0),
                error,
            ],
        )

    def run_info(self, run_id: str) -> tuple[str, str, int] | None:
        row = self._conn.execute(
            "SELECT config_hash, hash_function, hash_version FROM runs WHERE run_id = ?",
            [run_id],
        ).fetchone()
        return (row[0], row[1], int(row[2])) if row else None

    def table_result(self, run_id: str, table_name: str) -> dict[str, int] | None:
        row = self._conn.execute(
            """
            SELECT
                count(*),
                coalesce(sum(left_count), 0),
                coalesce(sum(right_count), 0),
                coalesce(sum(identical), 0),
                coalesce(sum(different), 0),
                coalesce(sum(left_only), 0),
                coalesce(sum(right_only), 0),
                coalesce(sum(duplicate_keys), 0),
                max(CASE WHEN status = 'mismatch' THEN 1 ELSE 0 END),
                max(CASE WHEN status = 'error' THEN 1 ELSE 0 END),
                max(CASE WHEN status = 'error_budget' THEN 1 ELSE 0 END)
            FROM chunks
            WHERE run_id = ? AND table_name = ?
            """,
            [run_id, table_name],
        ).fetchone()
        if row is None or row[0] == 0:
            return None
        return {
            "chunks": int(row[0]),
            "left_count": int(row[1]),
            "right_count": int(row[2]),
            "identical": int(row[3]),
            "different": int(row[4]),
            "left_only": int(row[5]),
            "right_only": int(row[6]),
            "duplicate_keys": int(row[7]),
            "mismatch": int(row[8]),
            "error": int(row[9]),
            "budget": int(row[10]),
        }

    def chunk_ids(self, run_id: str, table_name: str) -> list[str]:
        rows = self._conn.execute(
            "SELECT chunk_id FROM chunks WHERE run_id = ? AND table_name = ?",
            [run_id, table_name],
        ).fetchall()
        return [row[0] for row in rows]

    def pending_chunks(self, run_id: str, table_name: str) -> list[str]:
        placeholders = ", ".join("?" for _ in TERMINAL)
        rows = self._conn.execute(
            f"""
            SELECT chunk_id
            FROM chunks
            WHERE run_id = ? AND table_name = ? AND status NOT IN ({placeholders})
            ORDER BY chunk_id
            """,
            [run_id, table_name, *sorted(TERMINAL)],
        ).fetchall()
        return [row[0] for row in rows]

    def reset_in_progress(self, run_id: str) -> None:
        placeholders = ", ".join("?" for _ in IN_PROGRESS)
        self._conn.execute(
            f"UPDATE chunks SET status = 'pending' WHERE run_id = ? AND status IN ({placeholders})",
            [run_id, *sorted(IN_PROGRESS)],
        )

    def finish_run(self, run_id: str, status: str) -> None:
        self._conn.execute(
            "UPDATE runs SET status = ?, finished_at = now() WHERE run_id = ?",
            [status, run_id],
        )

    def summary(self, run_id: str) -> RunSummary:
        row = self._conn.execute(
            """
            SELECT
                r.status,
                (SELECT count(*) FROM table_runs t WHERE t.run_id = r.run_id),
                (SELECT count(*) FROM (
                    SELECT table_name FROM chunks
                    WHERE run_id = r.run_id
                    GROUP BY table_name
                    HAVING sum(different + left_only + right_only) > 0
                )),
                coalesce(sum(left_count), 0),
                coalesce(sum(right_count), 0),
                coalesce(sum(different), 0),
                coalesce(sum(left_only), 0),
                coalesce(sum(right_only), 0)
            FROM runs r
            LEFT JOIN chunks c ON c.run_id = r.run_id
            WHERE r.run_id = ?
            GROUP BY r.run_id, r.status
            """,
            [run_id],
        ).fetchone()
        if row is None:
            raise KeyError(run_id)
        return RunSummary(run_id, *row)

    def column_names(self) -> set[str]:
        rows = self._conn.execute("SELECT column_name FROM duckdb_columns()").fetchall()
        return {row[0] for row in rows}

    def close(self) -> None:
        self._conn.close()
