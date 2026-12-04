import json
import os
import uuid
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pytest

pypaimon = pytest.importorskip("pypaimon")
from pypaimon.schema.schema import Schema  # noqa: E402

from dqdiff.config.models import (  # noqa: E402
    ConnectionConfig,
    MappingConfig,
    RuntimeConfig,
    SourceRef,
    TableMapping,
)
from dqdiff.connectors.fake import FakeConnector  # noqa: E402
from dqdiff.connectors.paimon.connector import PaimonConnector  # noqa: E402
from dqdiff.connectors.paimon.dialect import PaimonDialect  # noqa: E402
from dqdiff.connectors.registry import ConnectorRegistry  # noqa: E402
from dqdiff.dialects.duckdb import DuckDBDialect  # noqa: E402
from dqdiff.dialects.registry import DialectRegistry  # noqa: E402
from dqdiff.engine.compare import DuckDiffEngine  # noqa: E402
from dqdiff.engine.orchestrator import Orchestrator  # noqa: E402
from dqdiff.runtime.duckdb_session import DuckDBSession  # noqa: E402
from dqdiff.state.store import StateStore  # noqa: E402

pytestmark = pytest.mark.real_aliyun

REGION = os.environ.get("DQDIFF_PAIMON_REGION", "ap-southeast-1")
CATALOG = os.environ.get("DQDIFF_PAIMON_CATALOG")
ENDPOINT = os.environ.get("DQDIFF_PAIMON_ENDPOINT", "https://dlfnext.ap-southeast-1.aliyuncs.com")
OSS_ENDPOINT = os.environ.get("DQDIFF_PAIMON_OSS_ENDPOINT", "oss-ap-southeast-1.aliyuncs.com")


def credentials() -> tuple[str, str]:
    access_key = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID")
    secret_key = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET")
    if access_key and secret_key:
        return access_key, secret_key
    config = json.loads((Path.home() / ".aliyun/config.json").read_text(encoding="utf-8"))
    profile = next(item for item in config["profiles"] if item["name"] == config["current"])
    return profile["access_key_id"], profile["access_key_secret"]


def enabled() -> bool:
    return os.environ.get("DQDIFF_REAL_ALIYUN") == "1" and bool(CATALOG)


pytestmark = [
    pytestmark,
    pytest.mark.skipif(not enabled(), reason="set DQDIFF_REAL_ALIYUN and DQDIFF_PAIMON_CATALOG"),
]


def rows() -> dict:
    return {
        "id": [1, 2, 3],
        "name": ["alpha", "héllo-世界", "gamma"],
        "amount": pa.array(
            [Decimal("1.2300"), Decimal("-4.5000"), Decimal("0.0000")],
            type=pa.decimal128(18, 4),
        ),
        "ts": pa.array(
            [
                datetime(2026, 1, 1, 0, 0, 0, 123456),
                datetime(2026, 1, 2, 0, 0, 0),
                None,
            ],
            type=pa.timestamp("us"),
        ),
    }


def changed() -> dict:
    data = rows()
    data["name"] = ["alpha", "CHANGED", "gamma"]
    return data


def run_comparison(database: str, tmp_path: Path):
    access_key, secret_key = credentials()
    secrets = {"access_key_id": access_key, "access_key_secret": secret_key}
    registry = ConnectorRegistry()
    registry.register(
        "paimon",
        lambda connection, secret: PaimonConnector(
            ConnectionConfig(
                type="paimon",
                options={
                    "region": REGION,
                    "catalog": CATALOG,
                    "endpoint": ENDPOINT,
                    "oss_endpoint": OSS_ENDPOINT,
                },
            ),
            secret,
        ),
    )
    registry.register(
        "fake",
        lambda connection, secret: FakeConnector(
            {"same": pa.table(rows()), "bad": pa.table(changed())}
        ),
    )
    dialects = DialectRegistry()
    dialects.register("duckdb", DuckDBDialect)
    dialects.register("fake", DuckDBDialect)
    dialects.register("paimon", PaimonDialect)
    for destination, expected in (("same", ("clean", 0)), ("bad", ("mismatch", 1))):
        config = MappingConfig(
            connections={
                "src": ConnectionConfig(type="paimon", options={}),
                "dst": ConnectionConfig(type="fake", options={}),
            },
            runtime=RuntimeConfig(temp_dir=tmp_path / "temp", max_rows_per_chunk=100),
            tables=[
                TableMapping(
                    name="cloud",
                    source=SourceRef(connection="src", database=database, table="items"),
                    destination=SourceRef(connection="dst", table=destination),
                    key=["id"],
                )
            ],
        )
        state = StateStore(tmp_path / f"state-{uuid.uuid4().hex}.duckdb")
        session = DuckDBSession(config.runtime)
        try:
            report = Orchestrator(
                config,
                state,
                registry,
                dialects,
                session,
                DuckDiffEngine(session),
                secrets={"src": secrets},
            ).run(uuid.uuid4().hex)
            outcome = report.tables[0]
            assert (report.status, outcome.different) == expected, outcome.error
        finally:
            state.close()
            session.close()


def test_paimon_clean_and_mismatch(tmp_path: Path):
    access_key, secret_key = credentials()
    options = {
        "metastore": "rest",
        "uri": ENDPOINT,
        "warehouse": CATALOG,
        "token.provider": "dlf",
        "dlf.region": REGION,
        "dlf.access-key-id": access_key,
        "dlf.access-key-secret": secret_key,
        "dlf.oss-endpoint": OSS_ENDPOINT,
    }
    catalog = pypaimon.CatalogFactory.create(options)
    database = f"dqdiff_validation_{uuid.uuid4().hex[:12]}"
    try:
        catalog.create_database(database, ignore_if_exists=False)
        catalog.create_table(
            f"{database}.items",
            Schema.from_pyarrow_schema(pa.table(rows()).schema),
            ignore_if_exists=False,
        )
        table = catalog.get_table(f"{database}.items")
        builder = table.new_batch_write_builder()
        writer = builder.new_write()
        commit = builder.new_commit()
        try:
            writer.write_arrow(pa.table(rows()))
            commit.commit(writer.prepare_commit())
        finally:
            writer.close()
            commit.close()
        run_comparison(database, tmp_path)
    finally:
        catalog.drop_database(database, ignore_if_not_exists=True, cascade=True)
