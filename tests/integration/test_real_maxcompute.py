import contextlib
import datetime as dt
import json
import os
import time
import uuid
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pytest

pytestmark = pytest.mark.real_aliyun


def _credentials() -> tuple[str, str]:
    access_key_id = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID")
    access_key_secret = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET")
    if access_key_id and access_key_secret:
        return access_key_id, access_key_secret
    config = json.loads((Path.home() / ".aliyun/config.json").read_text(encoding="utf-8"))
    profile = next(item for item in config["profiles"] if item["name"] == config["current"])
    return profile["access_key_id"], profile["access_key_secret"]


def _project() -> str:
    project = os.environ.get("DQDIFF_MAXCOMPUTE_PROJECT")
    if not project:
        pytest.skip("set DQDIFF_MAXCOMPUTE_PROJECT to a disposable MaxCompute project")
    return project


def _rows() -> tuple[pa.Table, pa.Table]:
    ids = pa.array([1, 2, 3], pa.int64())
    names = pa.array(["alpha", None, "hello"], pa.string())
    amounts = [Decimal("1.2000"), Decimal("-0.5000"), Decimal("123456789.1234")]
    good = pa.table(
        {
            "id": ids,
            "name": names,
            "amount": pa.array(amounts, pa.decimal128(18, 4)),
            "score": pa.array([0.1, -0.5, 1e20], pa.float64()),
            "created": pa.array(
                [
                    dt.datetime(2026, 12, 3, 1, 2, 3),
                    dt.datetime(2026, 12, 3, 2, 3, 4),
                    None,
                ],
                pa.timestamp("us"),
            ),
            "payload": pa.array([b"\x00\xff", b"\x01\x02", None], pa.binary()),
        }
    )
    bad = good.set_column(
        2,
        "amount",
        pa.array([amounts[0], Decimal("-0.5001"), amounts[2]], pa.decimal128(18, 4)),
    )
    return good, bad


def _run(
    project: str,
    endpoint: str,
    table: str,
    destination: pa.Table,
    destination_name: str,
    temp_dir: Path,
):
    from dqdiff.config.models import (
        ConnectionConfig,
        MappingConfig,
        RuntimeConfig,
        SourceRef,
        TableMapping,
    )
    from dqdiff.connectors.fake import FakeConnector
    from dqdiff.connectors.maxcompute.connector import MaxComputeConnector
    from dqdiff.connectors.registry import ConnectorRegistry
    from dqdiff.dialects.duckdb import DuckDBDialect
    from dqdiff.dialects.registry import DialectRegistry
    from dqdiff.engine.compare import DuckDiffEngine
    from dqdiff.engine.orchestrator import Orchestrator
    from dqdiff.runtime.duckdb_session import DuckDBSession
    from dqdiff.state.store import StateStore

    access_key_id, access_key_secret = _credentials()
    registry = ConnectorRegistry()
    registry.register(
        "maxcompute", lambda connection, secrets: MaxComputeConnector(connection, secrets)
    )
    registry.register(
        "fake",
        lambda connection, secrets: FakeConnector({destination_name: destination}),
    )
    dialects = DialectRegistry()
    dialects.load_entry_points()
    dialects.register("fake", DuckDBDialect)
    config = MappingConfig(
        connections={
            "src": ConnectionConfig(
                type="maxcompute", options={"project": project, "endpoint": endpoint}
            ),
            "dst": ConnectionConfig(type="fake"),
        },
        runtime=RuntimeConfig(temp_dir=temp_dir, max_rows_per_chunk=100),
        tables=[
            TableMapping(
                name="real",
                source=SourceRef(connection="src", table=table),
                destination=SourceRef(connection="dst", table=destination_name),
                key=["id"],
            )
        ],
    )
    state = StateStore(temp_dir / f"state-{uuid.uuid4().hex}.duckdb")
    session = DuckDBSession(config.runtime)
    try:
        return Orchestrator(
            config,
            state,
            registry,
            dialects,
            session,
            DuckDiffEngine(session),
            secrets={
                "src": {
                    "access_key_id": access_key_id,
                    "access_key_secret": access_key_secret,
                }
            },
        ).run(uuid.uuid4().hex)
    finally:
        session.close()
        state.close()


def test_maxcompute_clean_and_mismatch(tmp_path):
    if os.environ.get("DQDIFF_REAL_ALIYUN") != "1":
        pytest.skip("set DQDIFF_REAL_ALIYUN=1 to run Aliyun validation")
    import odps

    project = _project()
    endpoint = os.environ.get(
        "DQDIFF_MAXCOMPUTE_ENDPOINT",
        "https://service.ap-southeast-1.maxcompute.aliyun.com/api",
    )
    access_key_id, access_key_secret = _credentials()
    client = odps.ODPS(
        access_id=access_key_id,
        secret_access_key=access_key_secret,
        project=project,
        endpoint=endpoint,
    )
    table = f"dqdiff_validation_{int(time.time())}"
    try:
        client.execute_sql(
            f"CREATE TABLE {table} (id BIGINT, name STRING, amount DECIMAL(18,4), "
            "score DOUBLE, created DATETIME, payload BINARY);"
        ).wait_for_success()
        client.execute_sql(
            f"INSERT INTO {table} VALUES "
            "(1,'alpha',1.2000,0.1,DATETIME '2026-12-03 09:02:03',UNHEX('00FF')),"
            "(2,NULL,-0.5000,-0.5,DATETIME '2026-12-03 10:03:04',UNHEX('0102')),"
            "(3,'hello',123456789.1234,1e20,NULL,NULL);"
        ).wait_for_success()
        good, bad = _rows()
        clean = _run(project, endpoint, table, good, "same", tmp_path)
        mismatch = _run(project, endpoint, table, bad, "bad", tmp_path)
        assert clean.status == "clean", clean.tables[0].error
        assert mismatch.status == "mismatch", mismatch.tables[0].error
        assert mismatch.tables[0].different == 1
    finally:
        with contextlib.suppress(Exception):
            client.delete_table(table)
