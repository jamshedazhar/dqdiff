import hashlib
import json
import secrets as pysecrets
import time
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime

import psutil

from dqdiff.config.models import CONNECTOR_TYPES, ConnectionConfig, MappingConfig
from dqdiff.config.validation import validate_mapping
from dqdiff.connectors.base import Connector
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.dialects.registry import DialectRegistry
from dqdiff.engine.compare import DiffEngine, Drilldown
from dqdiff.engine.fingerprint import FingerprintEngine
from dqdiff.engine.plan import ComparisonPlan, compared_names, schema_hash
from dqdiff.errors import MemoryBudgetExceeded
from dqdiff.planner.chunks import Chunk, plan_chunks
from dqdiff.queries.generator import QueryGenerator
from dqdiff.runtime.duckdb_session import DuckDBSession
from dqdiff.runtime.memory_guard import MemoryGuard
from dqdiff.runtime.paths import parse_size, safe_run_id, sweep_staging
from dqdiff.runtime.paths import staging_root as run_staging_root
from dqdiff.runtime.query_log import QueryLoggingConnector
from dqdiff.runtime.staging import StagingArea
from dqdiff.schema.diff import compare_schemas
from dqdiff.schema.normalize import normalize_columns
from dqdiff.security.redact import redact_text
from dqdiff.state.store import StateStore


@dataclass
class TableOutcome:
    name: str
    status: str
    chunks: int = 0
    identical: int = 0
    different: int = 0
    left_only: int = 0
    right_only: int = 0
    duplicate_keys: int = 0
    rows_scanned: int = 0
    schema_status: str = "unknown"
    schema_columns: list[dict[str, str | None]] = field(default_factory=list)
    elapsed_ms: int = 0
    error: str | None = None


@dataclass
class RuntimeStats:
    duckdb_memory_limit: str
    rss_guard_percent: int
    threads: int
    max_rows_per_chunk: int
    max_temp_bytes: str
    temp_dir: str
    peak_rss_bytes: int


@dataclass
class RunReport:
    run_id: str
    status: str
    tables: list[TableOutcome] = field(default_factory=list)
    hash_function: str = "md5"
    hash_version: int = 2
    started_at: str = ""
    finished_at: str = ""
    duration_ms: int = 0
    staged_bytes: int = 0
    runtime: RuntimeStats | None = None


class Orchestrator:
    def __init__(
        self,
        config: MappingConfig,
        state: StateStore,
        connectors: ConnectorRegistry,
        dialects: DialectRegistry,
        session: DuckDBSession,
        diff_engine: DiffEngine,
        secrets: dict[str, dict[str, str]] | None = None,
        log_queries: bool = False,
    ) -> None:
        validate_mapping(
            config,
            known_connector_types=set(CONNECTOR_TYPES) | connectors.registered_types(),
        )
        self.config = config
        self.state = state
        self.connectors = connectors
        self.dialects = dialects
        self.session = session
        self.diff_engine = diff_engine
        self.secrets = secrets or {}
        self.log_queries = log_queries
        self.generator = QueryGenerator()
        self._open_connectors: dict[str, Connector] = {}

    def _config_hash(self) -> str:
        payload = json.dumps(self.config.model_dump(mode="json"), sort_keys=True)
        return hashlib.md5(payload.encode(), usedforsecurity=False).hexdigest()

    def run(self, run_id: str, resume: bool = False) -> RunReport:
        run_id = safe_run_id(run_id)
        started = time.perf_counter()
        started_at = datetime.now(UTC).isoformat()
        sweep_staging(self.config.runtime.temp_dir, keep_run_id=run_id)
        config_hash = self._config_hash()
        if not resume:
            self.state.create_run(
                run_id,
                config_hash,
                self.config.runtime.hash_function,
                self.config.runtime.hash_version,
            )
        else:
            info = self.state.run_info(run_id)
            if info is None:
                raise ValueError(f"cannot resume unknown run: {run_id}")
            if info[0] != config_hash:
                raise ValueError("cannot resume: mapping changed since the original run")
            if info[1:] != (
                self.config.runtime.hash_function,
                self.config.runtime.hash_version,
            ):
                raise ValueError("cannot resume: hash configuration changed")
            self.state.reset_in_progress(run_id)

        staging = StagingArea(
            self.session,
            run_staging_root(self.config.runtime.temp_dir, run_id),
            pysecrets.token_urlsafe(24),
            max_bytes=parse_size(self.config.runtime.max_temp_bytes),
        )
        guard = MemoryGuard(
            lambda: psutil.Process().memory_info().rss,
            self.config.runtime.rss_guard_percent,
        )
        outcomes = []
        try:
            try:
                for table in self.config.tables:
                    try:
                        outcomes.append(self._run_table(table, run_id, staging, guard, resume))
                    except Exception as exc:
                        self._discard_connectors(table)
                        message = redact_text(str(exc), self.secrets)
                        status = "error_budget" if isinstance(exc, MemoryBudgetExceeded) else "error"
                        self.state.set_table_status(run_id, table.name, status, message)
                        outcomes.append(TableOutcome(table.name, status, error=message))
                status = _run_status(outcomes)
                self.state.finish_run(run_id, status)
                return RunReport(
                    run_id,
                    status,
                    outcomes,
                    hash_function=self.config.runtime.hash_function,
                    hash_version=self.config.runtime.hash_version,
                    started_at=started_at,
                    finished_at=datetime.now(UTC).isoformat(),
                    duration_ms=int((time.perf_counter() - started) * 1000),
                    staged_bytes=staging.total_bytes_written,
                    runtime=RuntimeStats(
                        duckdb_memory_limit=self.config.runtime.duckdb_memory_limit,
                        rss_guard_percent=self.config.runtime.rss_guard_percent,
                        threads=self.config.runtime.threads,
                        max_rows_per_chunk=self.config.runtime.max_rows_per_chunk,
                        max_temp_bytes=self.config.runtime.max_temp_bytes,
                        temp_dir=str(self.config.runtime.temp_dir),
                        peak_rss_bytes=guard.peak_rss_bytes,
                    ),
                )
            finally:
                self._close_connectors()
        finally:
            try:
                staging.cleanup()
            except Exception:
                self.state.finish_run(run_id, "error")
                raise

    def _run_table(self, table, run_id, staging, guard, resume):
        table_started = time.perf_counter()
        self.state.upsert_table(run_id, table.name, table.effective_mode)
        source_config = self.config.connections[table.source.connection]
        destination_config = self.config.connections[table.destination.connection]
        source_connector = self._connector(table.source.connection, source_config)
        destination_connector = self._connector(table.destination.connection, destination_config)
        source_dialect = self.dialects.get(source_connector.dialect_name)
        destination_dialect = self.dialects.get(destination_connector.dialect_name)
        source_columns = normalize_columns(source_connector.get_columns(table.source), table.column_map)
        destination_columns = normalize_columns(destination_connector.get_columns(table.destination))
        self.state.upsert_table(run_id, table.name, table.effective_mode)
        schema = compare_schemas(source_columns, destination_columns, set(table.exclude_columns))
        self.state.set_table_status(run_id, table.name, "schema_checked")
        key = list(table.key or ())
        compared = set(compared_names(table, source_columns))
        compatible = schema.is_compatible(compared, set(key))
        schema_status = (
            "compatible" if compatible else "warning" if table.compare.allow_schema_mismatch else "incompatible"
        )
        if table.effective_mode == "schema_only":
            status = "schema_only" if compatible else "schema_mismatch"
            self.state.set_table_status(run_id, table.name, status)
            return TableOutcome(
                table.name,
                status,
                schema_status=schema_status,
                schema_columns=_schema_columns(schema),
                elapsed_ms=int((time.perf_counter() - table_started) * 1000),
            )
        if not compatible:
            if table.compare.allow_schema_mismatch:
                self.state.set_table_status(run_id, table.name, "schema_warning")
            else:
                self.state.set_table_status(run_id, table.name, "incompatible")
                return TableOutcome(
                    table.name,
                    "incompatible",
                    schema_status=schema_status,
                    schema_columns=_schema_columns(schema),
                    elapsed_ms=int((time.perf_counter() - table_started) * 1000),
                )

        plan = ComparisonPlan.build(
            table,
            source_columns,
            destination_columns,
            allow_missing=table.compare.allow_schema_mismatch,
        )
        current_schema_hash = schema_hash(
            table,
            source_columns,
            destination_columns,
            self.config.runtime.hash_version,
        )
        prior_table = self.state.table_info(run_id, table.name)
        if prior_table and prior_table[1] != current_schema_hash:
            self.state.invalidate_table(run_id, table.name)
        self.state.upsert_table(run_id, table.name, table.effective_mode, current_schema_hash)
        source_active = list(plan.source_active)
        destination_active = list(plan.destination_active)
        source_drill = list(plan.source_drill)
        destination_drill = list(plan.destination_drill)
        drill_options = table.compare.model_copy(
            update={
                "columns": sorted(plan.compared),
                "ignore": [],
            }
        )

        chunks = plan_chunks(
            table.source,
            source_connector,
            table.destination,
            destination_connector,
            table.key,
            table.chunk_by,
            self.config.runtime.max_rows_per_chunk,
            source_columns=source_columns,
            destination_columns=destination_columns,
            source_dialect=source_dialect,
            destination_dialect=destination_dialect,
            single_chunk=table.single_chunk,
        )
        pending = self._prepare_chunks(run_id, table, chunks, resume)
        if resume and not pending:
            prior_result = self.state.table_result(run_id, table.name)
            if prior_result is not None:
                return self._resume_outcome(run_id, table.name, prior_result)
        fingerprinter = FingerprintEngine(
            self.generator,
            staging,
            self.session,
            guard,
            segment_prepass=self.config.runtime.segment_prepass,
        )
        outcome = TableOutcome(table.name, "clean", chunks=len(chunks))
        for chunk in chunks:
            if chunk.id not in pending:
                continue
            self.state.set_chunk_status(
                run_id,
                table.name,
                chunk.id,
                "keyhash",
                predicate_hash=_predicate_hash(chunk),
            )
            result = fingerprinter.run(
                table.source,
                source_connector,
                table.destination,
                destination_connector,
                source_active,
                table.key,
                chunk,
                source_dialect,
                self.config.runtime.hash_function,
                destination_dialect=destination_dialect,
                destination_columns=destination_active,
                exact=table.effective_mode == "exact",
            )
            counts = _counts(result)
            if table.key and result.different_keys is not None:
                drill = Drilldown(
                    self.session,
                    staging,
                    self.diff_engine,
                    self.generator,
                    guard=guard,
                ).run(
                    table.source,
                    source_connector,
                    table.destination,
                    destination_connector,
                    source_drill,
                    table.key,
                    result.different_keys,
                    drill_options,
                    destination_columns=destination_drill,
                )
                if table.effective_mode == "exact":
                    counts.update(
                        identical=drill.identical,
                        different=drill.different,
                        left_only=drill.left_only,
                        right_only=drill.right_only,
                    )
                    result = replace(
                        result,
                        status=("mismatch" if drill.different or drill.left_only or drill.right_only else "clean"),
                    )
                elif not result.different_keys_truncated:
                    counts["different"] = drill.different
                    if not drill.different and not counts["left_only"] and not counts["right_only"]:
                        result = replace(result, status="clean")
            self.state.set_chunk_status(run_id, table.name, chunk.id, result.status, counts=counts)
            if result.status == "mismatch":
                outcome.status = "mismatch"
                outcome.different += counts.get("different", 0)
                outcome.left_only += counts.get("left_only", 0)
                outcome.right_only += counts.get("right_only", 0)
                outcome.duplicate_keys += result.duplicate_keys
        final = self.state.table_result(run_id, table.name)
        if final is not None:
            status = (
                "mismatch"
                if final["mismatch"]
                else "error_budget"
                if final["budget"]
                else "error"
                if final["error"]
                else "clean"
            )
            outcome = TableOutcome(
                table.name,
                status,
                chunks=final["chunks"],
                identical=final["identical"],
                different=final["different"],
                left_only=final["left_only"],
                right_only=final["right_only"],
                duplicate_keys=final["duplicate_keys"],
                rows_scanned=final["left_count"] + final["right_count"],
                schema_status=schema_status,
            )
        outcome.elapsed_ms = int((time.perf_counter() - table_started) * 1000)
        self.state.set_table_status(run_id, table.name, outcome.status)
        return outcome

    def _connector(self, name: str, connection: ConnectionConfig) -> Connector:
        connector = self._open_connectors.get(name)
        if connector is None:
            connector = self.connectors.open(connection, self.secrets.get(name, {}))
            if self.log_queries:
                connector = QueryLoggingConnector(connector, name, self.secrets.get(name, {}))
            self._open_connectors[name] = connector
        return connector

    def _discard_connectors(self, table) -> None:
        for name in {table.source.connection, table.destination.connection}:
            connector = self._open_connectors.pop(name, None)
            if connector is not None:
                connector.close()

    def _close_connectors(self) -> None:
        for connector in self._open_connectors.values():
            connector.close()
        self._open_connectors.clear()

    def _resume_outcome(
        self,
        run_id: str,
        table_name: str,
        prior: dict[str, int],
    ) -> TableOutcome:
        status = (
            "mismatch"
            if prior["mismatch"]
            else "error_budget"
            if prior["budget"]
            else "error"
            if prior["error"]
            else "clean"
        )
        self.state.set_table_status(run_id, table_name, status)
        return TableOutcome(
            table_name,
            status,
            chunks=prior["chunks"],
            identical=prior["identical"],
            different=prior["different"],
            left_only=prior["left_only"],
            right_only=prior["right_only"],
            duplicate_keys=prior["duplicate_keys"],
            rows_scanned=prior["left_count"] + prior["right_count"],
            schema_status="unknown",
        )

    def _prepare_chunks(self, run_id, table, chunks: list[Chunk], resume: bool) -> set[str]:
        new_ids = {chunk.id for chunk in chunks}
        if resume:
            old_ids = set(self.state.chunk_ids(run_id, table.name))
            if old_ids == new_ids:
                pending = set(self.state.pending_chunks(run_id, table.name))
                if pending:
                    return pending
                return set()
            if old_ids:
                self.state.invalidate_table(run_id, table.name)
        for chunk in chunks:
            self.state.set_chunk_status(
                run_id,
                table.name,
                chunk.id,
                "pending",
                predicate_hash=_predicate_hash(chunk),
            )
        return new_ids


def _predicate_hash(chunk: Chunk) -> str:
    payload = repr(tuple((item.column, item.op, item.value) for item in chunk.predicates))
    return hashlib.md5(payload.encode(), usedforsecurity=False).hexdigest()


def _schema_columns(schema) -> list[dict[str, str | None]]:
    return [
        {
            "name": column.name,
            "left_type": column.left_type,
            "right_type": column.right_type,
            "status": column.status,
        }
        for column in schema.columns
        if column.status != "identical"
    ]


def _counts(result) -> dict[str, int]:
    return {
        "left_count": result.left_count,
        "right_count": result.right_count,
        "identical": result.identical,
        "different": result.different,
        "left_only": result.left_only,
        "right_only": result.right_only,
        "duplicate_keys": result.duplicate_keys,
    }


def _run_status(outcomes: list[TableOutcome]) -> str:
    if any(outcome.status in {"error", "error_budget", "incompatible"} for outcome in outcomes):
        return "error"
    if any(outcome.status in {"mismatch", "schema_mismatch"} for outcome in outcomes):
        return "mismatch"
    return "clean"
