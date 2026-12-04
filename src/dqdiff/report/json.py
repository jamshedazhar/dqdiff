import json
from dataclasses import asdict

from dqdiff.engine.orchestrator import RunReport


def format_json(report: RunReport) -> str:
    payload = {
        "run_id": report.run_id,
        "status": report.status,
        "hash": {"function": report.hash_function, "version": report.hash_version},
        "window": {
            "started_at": report.started_at,
            "finished_at": report.finished_at,
            "duration_ms": report.duration_ms,
        },
        "staged_bytes": report.staged_bytes,
        "runtime": asdict(report.runtime) if report.runtime else None,
        "tables": [asdict(table) for table in report.tables],
    }
    return json.dumps(payload, indent=2, default=str)
