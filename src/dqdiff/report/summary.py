from dqdiff.engine.orchestrator import RunReport


def format_summary(report: RunReport) -> str:
    lines = [
        f"run {report.run_id}: {report.status}",
        f"hash {report.hash_function} v{report.hash_version}\t"
        f"duration_ms={report.duration_ms}\tstaged_bytes={report.staged_bytes}",
    ]
    if report.runtime is not None:
        lines.append(
            f"memory_limit={report.runtime.duckdb_memory_limit}\t"
            f"peak_rss={report.runtime.peak_rss_bytes}\t"
            f"rss_guard_percent={report.runtime.rss_guard_percent}"
        )
    for table in report.tables:
        line = (
            f"{table.name}\t{table.status}\tschema={table.schema_status}"
            f"\tchunks={table.chunks}\tidentical={table.identical}"
            f"\tdifferent={table.different}\tleft_only={table.left_only}"
            f"\tright_only={table.right_only}\tduplicate_keys={table.duplicate_keys}"
            f"\trows_scanned={table.rows_scanned}\telapsed_ms={table.elapsed_ms}"
        )
        if table.error:
            line += f"\terror={table.error}"
        lines.append(line)
    return "\n".join(lines)
