import contextlib
import os
import uuid
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

boto3 = pytest.importorskip("boto3")

from dqdiff.config.models import (  # noqa: E402
    ConnectionConfig,
    MappingConfig,
    RuntimeConfig,
    SourceRef,
    TableMapping,
)
from dqdiff.connectors.fake import FakeConnector  # noqa: E402
from dqdiff.connectors.glue_hive.connector import GlueHiveConnector  # noqa: E402
from dqdiff.connectors.glue_iceberg.connector import GlueIcebergConnector  # noqa: E402
from dqdiff.connectors.registry import ConnectorRegistry  # noqa: E402
from dqdiff.dialects.duckdb import DuckDBDialect  # noqa: E402
from dqdiff.dialects.registry import DialectRegistry  # noqa: E402
from dqdiff.engine.compare import DuckDiffEngine  # noqa: E402
from dqdiff.engine.orchestrator import Orchestrator  # noqa: E402
from dqdiff.runtime.duckdb_session import DuckDBSession  # noqa: E402
from dqdiff.state.store import StateStore  # noqa: E402

pytestmark = pytest.mark.real_aws

REGION = os.environ.get("DQDIFF_GLUE_REGION", "ap-southeast-1")
BUCKET = os.environ.get("DQDIFF_GLUE_BUCKET")
ACCOUNT_ID = os.environ.get("DQDIFF_GLUE_ACCOUNT_ID")


def enabled() -> bool:
    return os.environ.get("DQDIFF_REAL_AWS") == "1" and bool(BUCKET) and bool(ACCOUNT_ID)


pytestmark = [
    pytestmark,
    pytest.mark.skipif(
        not enabled(), reason="set DQDIFF_REAL_AWS, DQDIFF_GLUE_BUCKET, and DQDIFF_GLUE_ACCOUNT_ID"
    ),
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


def delete_prefix(s3, prefix: str) -> None:
    response = s3.list_objects_v2(Bucket=BUCKET, Prefix=prefix)
    objects = [{"Key": item["Key"]} for item in response.get("Contents", [])]
    if objects:
        s3.delete_objects(Bucket=BUCKET, Delete={"Objects": objects})


def run_comparison(connector_type, connector_class, database: str, table: str, tmp_path: Path):
    registry = ConnectorRegistry()
    registry.register(
        connector_type,
        lambda connection, secrets: connector_class(
            ConnectionConfig(
                type=connector_type,
                options={"region": REGION, "account_id": ACCOUNT_ID},
            ),
            secrets,
        ),
    )
    registry.register(
        "fake",
        lambda connection, secrets: FakeConnector(
            {"same": pa.table(rows()), "bad": pa.table(changed())}
        ),
    )
    dialects = DialectRegistry()
    dialects.register("duckdb", DuckDBDialect)
    dialects.register("fake", DuckDBDialect)
    outcomes = []
    for destination, expected in (("same", ("clean", 0)), ("bad", ("mismatch", 1))):
        config = MappingConfig(
            connections={
                "src": ConnectionConfig(type=connector_type, options={}),
                "dst": ConnectionConfig(type="fake", options={}),
            },
            runtime=RuntimeConfig(temp_dir=tmp_path / "temp", max_rows_per_chunk=100),
            tables=[
                TableMapping(
                    name="cloud",
                    source=SourceRef(connection="src", database=database, table=table),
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
            ).run(uuid.uuid4().hex)
            outcome = report.tables[0]
            assert (report.status, outcome.different) == expected, outcome.error
            outcomes.append(outcome)
        finally:
            state.close()
            session.close()
    return outcomes


def test_glue_hive_clean_and_mismatch(tmp_path: Path):
    s3 = boto3.client("s3", region_name=REGION)
    glue = boto3.client("glue", region_name=REGION)
    database = f"dqdiff_validation_{uuid.uuid4().hex[:12]}"
    prefix = f"dqdiff-validation/{database}"
    location = f"s3://{BUCKET}/{prefix}/"
    parquet = tmp_path / "items.parquet"
    pq.write_table(pa.table(rows()), parquet)
    try:
        glue.create_database(DatabaseInput={"Name": database})
        s3.upload_file(str(parquet), BUCKET, f"{prefix}/items.parquet")
        glue.create_table(
            DatabaseName=database,
            TableInput={
                "Name": "items",
                "StorageDescriptor": {
                    "Columns": [
                        {"Name": "id", "Type": "bigint"},
                        {"Name": "name", "Type": "string"},
                        {"Name": "amount", "Type": "decimal(18,4)"},
                        {"Name": "ts", "Type": "timestamp"},
                    ],
                    "Location": location,
                    "InputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                    "OutputFormat": (
                        "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"
                    ),
                    "SerdeInfo": {
                        "SerializationLibrary": (
                            "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
                        ),
                        "Parameters": {"serialization.format": "1"},
                    },
                    "Compressed": False,
                    "NumberOfBuckets": -1,
                    "SortColumns": [],
                    "StoredAsSubDirectories": False,
                },
                "PartitionKeys": [],
                "TableType": "EXTERNAL_TABLE",
                "Parameters": {"classification": "parquet", "EXTERNAL": "TRUE"},
            },
        )
        run_comparison("glue_hive", GlueHiveConnector, database, "items", tmp_path)
    finally:
        with contextlib.suppress(Exception):
            glue.delete_table(DatabaseName=database, Name="items")
        with contextlib.suppress(Exception):
            glue.delete_database(Name=database)
        delete_prefix(s3, prefix)


def test_glue_iceberg_clean_and_mismatch(tmp_path: Path):
    load_catalog = pytest.importorskip("pyiceberg.catalog").load_catalog
    from pyiceberg.schema import Schema
    from pyiceberg.types import DecimalType, LongType, NestedField, StringType, TimestampType

    s3 = boto3.client("s3", region_name=REGION)
    database = f"dqdiff_validation_{uuid.uuid4().hex[:12]}"
    prefix = f"iceberg/{database}"
    catalog = load_catalog(
        "glue",
        **{"type": "glue", "warehouse": f"s3://{BUCKET}/iceberg", "region": REGION},
    )
    try:
        catalog.create_namespace(database)
        table = catalog.create_table(
            f"{database}.items",
            schema=Schema(
                NestedField(1, "id", LongType(), required=False),
                NestedField(2, "name", StringType(), required=False),
                NestedField(3, "amount", DecimalType(18, 4), required=False),
                NestedField(4, "ts", TimestampType(), required=False),
            ),
            location=f"s3://{BUCKET}/{prefix}/items",
        )
        table.append(pa.table(rows()))
        run_comparison("glue_iceberg", GlueIcebergConnector, database, "items", tmp_path)
    finally:
        with contextlib.suppress(Exception):
            catalog.drop_table(f"{database}.items")
        with contextlib.suppress(Exception):
            catalog.drop_namespace(database)
        delete_prefix(s3, prefix)
