import os
import sys
import types

import pyarrow as pa
import pytest

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.paimon.connector import PaimonConnector
from dqdiff.connectors.paimon.dialect import PaimonDialect
from dqdiff.connectors.paimon.submit_query import PaimonSubmitQueryExecutor, QueryStatus
from dqdiff.connectors.registry import ConnectorRegistry
from dqdiff.errors import ConnectorNotInstalledError, DqdiffError


@pytest.fixture
def fake_pypaimon(monkeypatch):
    created = {}

    class CatalogFactory:
        @staticmethod
        def create(options):
            created["options"] = options
            return object()

    class RustReader:
        def __init__(self, table):
            self.schema = table.schema
            self._table = table

        def __iter__(self):
            return iter(self._table.to_batches())

    class SQLContext:
        def register_catalog(self, name, options):
            created["registered"] = (name, options)

        def set_current_catalog(self, name):
            created["current"] = name

        def sql(self, sql):
            created.setdefault("sql", []).append(sql)
            if "LIMIT 0" in sql:
                return []
            return pa.table({"id": pa.array([], type=pa.int64())})

        def sql_stream(self, sql):
            created.setdefault("sql", []).append(sql)
            created.setdefault("streams", []).append(sql)
            return RustReader(pa.table({"id": pa.array([], type=pa.int64())}))

    module = types.ModuleType("pypaimon")
    module.CatalogFactory = CatalogFactory
    module.SQLContext = SQLContext
    monkeypatch.setitem(sys.modules, "pypaimon", module)
    return created


def config(**options):
    return ConnectionConfig(
        type="paimon",
        options={"region": "cn-hangzhou", "catalog": "sales_lake", **options},
    )


def test_dlf_catalog_options_resolve_secrets(fake_pypaimon):
    connector = PaimonConnector(
        config(endpoint="cn-hangzhou-vpc.dlf.aliyuncs.com"),
        {"access_key_id": "id", "access_key_secret": "key"},
    )
    connector.connect()

    options = fake_pypaimon["options"]
    assert options["metastore"] == "rest"
    assert options["warehouse"] == "sales_lake"
    assert options["token.provider"] == "dlf"
    assert options["dlf.region"] == "cn-hangzhou"
    assert options["dlf.access-key-id"] == "id"
    assert options["dlf.access-key-secret"] == "key"
    assert fake_pypaimon["current"] == "paimon"


def test_dialect_uses_datafusion_canonical_casts():
    sql = PaimonDialect().row_hash(
        [ColumnInfo("id", "BIGINT"), ColumnInfo("ts", "TIMESTAMP")], None, "md5"
    )

    assert "md5(" in sql
    assert "CASE WHEN" in sql
    assert "date_format(" in sql
    assert "%Y-%m-%d %H:%M:%S%.6f" in sql
    assert "strftime(" not in sql


def test_datafusion_execute_arrow(fake_pypaimon):
    connector = PaimonConnector(config(), {})
    connector.connect()

    assert connector.execute_arrow("SELECT 1").read_all().num_rows == 0


def test_datafusion_get_columns_keeps_empty_schema(fake_pypaimon):
    connector = PaimonConnector(config(), {})
    connector.connect()

    columns = connector.get_columns(SourceRef(connection="paimon", table="orders"))

    assert [column.name for column in columns] == ["id"]


def test_dlf_public_oss_endpoint_is_forwarded(fake_pypaimon):
    connector = PaimonConnector(
        config(oss_endpoint="oss-ap-southeast-1.aliyuncs.com"),
        {},
    )
    connector.connect()

    assert fake_pypaimon["options"]["dlf.oss-endpoint"] == "oss-ap-southeast-1.aliyuncs.com"


def test_scan_by_keys_filters_in_sql(fake_pypaimon):
    connector = PaimonConnector(config(), {})
    connector.connect()
    connector.scan_by_keys(
        SourceRef(connection="paimon", database="sales", table="orders"),
        ["id"],
        pa.table({"id": [1, 2]}),
        ["name"],
    )

    sql = fake_pypaimon["sql"][-1]
    assert "IN (('1'), ('2'))" in sql
    assert '"sales"."orders"' in sql
    assert '"name"' in sql


def test_scan_by_keys_batches_large_key_sets(fake_pypaimon):
    connector = PaimonConnector(config(key_batch_size=1000), {})
    connector.connect()

    reader = connector.scan_by_keys(
        SourceRef(connection="paimon", database="sales", table="orders"),
        ["id"],
        pa.table({"id": list(range(2501))}),
        ["name"],
    )
    reader.read_all()

    assert len(fake_pypaimon["sql"]) == 3


def test_submit_query_polls_until_completed():
    statuses = iter([QueryStatus("RUNNING"), QueryStatus("COMPLETED", "oss/result")])
    sleeps = []
    executor = PaimonSubmitQueryExecutor(
        submit=lambda sql: "q1",
        status=lambda query_id: next(statuses),
        read=lambda url: pa.table({"value": [1, 2]}),
        sleep=sleeps.append,
    )

    table = executor.execute("SELECT 1")

    assert table.to_pylist() == [{"value": 1}, {"value": 2}]
    assert len(sleeps) == 1


def test_submit_query_failure_is_explicit():
    executor = PaimonSubmitQueryExecutor(
        submit=lambda sql: "q1",
        status=lambda query_id: QueryStatus("FAILED", error="SQL_ERROR"),
        read=lambda url: pa.table({}),
    )

    with pytest.raises(DqdiffError, match="SQL_ERROR"):
        executor.execute("SELECT 1")


def test_submit_query_rejects_truncated_results():
    executor = PaimonSubmitQueryExecutor(
        submit=lambda sql: "q1",
        status=lambda query_id: QueryStatus("COMPLETED", "oss/result"),
        read=lambda url: pa.table({"value": list(range(10))}),
        limit=10,
    )

    with pytest.raises(DqdiffError, match="10-row limit"):
        executor.execute("SELECT 1")


def test_missing_pypaimon_reports_extra(monkeypatch):
    monkeypatch.setitem(sys.modules, "pypaimon", None)
    registry = ConnectorRegistry()
    registry.register("paimon", lambda connection, secrets: PaimonConnector(connection, secrets))

    with pytest.raises(ConnectorNotInstalledError, match=r"dqdiff\[paimon\]"):
        registry.open(config(), {})


@pytest.mark.live
@pytest.mark.skipif(not os.environ.get("DQDIFF_REAL_ALIYUN"), reason="requires DLF credentials")
def test_live_paimon_read():
    connector = PaimonConnector(
        config(endpoint=os.environ["DQDIFF_PAIMON_ENDPOINT"]),
        {
            "access_key_id": os.environ["DQDIFF_PAIMON_KEY_ID"],
            "access_key_secret": os.environ["DQDIFF_PAIMON_KEY_SECRET"],
        },
    )
    connector.connect()
    try:
        assert connector.execute_arrow("SELECT 1").read_all().num_rows == 1
    finally:
        connector.close()
