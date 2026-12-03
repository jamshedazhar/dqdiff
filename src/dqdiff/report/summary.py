from dqdiff.engine.orchestrator import RunReport


def format_summary(report: RunReport) -> str:
    lines = [f"run {report.run_id}: {report.status}"]
    for table in report.tables:
        line = (
            f"{table.name}\t{table.status}\tchunks={table.chunks}"
            f"\tdifferent={table.different}\tleft_only={table.left_only}"
            f"\tright_only={table.right_only}\tduplicate_keys={table.duplicate_keys}"
        )
        if table.error:
            line += f"\terror={table.error}"
        lines.append(line)
    return "\n".join(lines)
