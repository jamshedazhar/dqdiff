import sys

import pyarrow as pa
import pytest

from dqdiff.config.models import ConnectionConfig, SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.connectors.maxcompute.connector import MaxComputeConnector
from dqdiff.connectors.maxcompute.dialect import MaxComputeDialect


def test_dialect_uses_maxcompute_sql():
    dialect = MaxComputeDialect()
    sql = dialect.row_hash(
        [ColumnInfo("id", "BIGINT"), ColumnInfo("ts", "TIMESTAMP")],
        None,
        "md5",
    )

    assert "MD5(" in sql
    assert "TO_CHAR(" in sql
    assert "%E6S" in sql
    assert "'UTC'" in sql
    assert "`id`" in sql


def test_dialect_uses_to_char_for_date_values():
    sql = MaxComputeDialect().row_hash([ColumnInfo("d", "DATE")], None, "md5")

    assert "TO_CHAR(" in sql
    assert "DATE_FORMAT(" not in sql


def test_scan_by_keys_batches_large_key_sets(monkeypatch):
    instance = MaxComputeConnector(ConnectionConfig(type="maxcompute"), {})
    captured = []

    def fake_execute(sql):
        captured.append(sql)
        return pa.table({"name": []}).to_reader()

    monkeypatch.setattr(instance, "execute_arrow", fake_execute)
    reader = instance.scan_by_keys(
        SourceRef(connection="maxcompute", table="orders"),
        ["id"],
        pa.table({"id": list(range(2501))}),
        ["name"],
    )
    reader.read_all()

    assert len(captured) == 3


def test_missing_pyodps_raises_import_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "odps", None)
    connector = MaxComputeConnector(ConnectionConfig(type="maxcompute"), {})

    with pytest.raises(ImportError):
        connector.connect()


def test_scan_by_keys_builds_bounded_sql(monkeypatch):
    connector = MaxComputeConnector(ConnectionConfig(type="maxcompute"), {})
    captured = {}

    def fake_execute(sql):
        captured["sql"] = sql
        return pa.table({"name": []}).to_reader()

    monkeypatch.setattr(connector, "execute_arrow", fake_execute)
    connector.scan_by_keys(
        SourceRef(connection="mc", table="orders"),
        ["id"],
        pa.table({"id": [1, 2]}),
        ["name"],
    )

    assert "IN" in captured["sql"]
    assert "'1'" in captured["sql"]
    assert "'2'" in captured["sql"]
