import pyarrow as pa
import pytest


def test_query_logging_connector_logs_sql_timing_and_rows(capsys):
    from dqdiff.connectors.fake import FakeConnector
    from dqdiff.runtime.query_log import QueryLoggingConnector

    fake = FakeConnector({"t": pa.table({"id": [1, 2]})})
    connector = QueryLoggingConnector(fake, "source", {"password": "secret"})

    table = connector.execute_arrow("SELECT * FROM t WHERE id IN (1, 2) AND 'secret' = 'secret'").read_all()

    assert table.num_rows == 2
    err = capsys.readouterr().err
    assert "[query] source start" in err
    assert "SELECT * FROM t" in err
    assert "secret" not in err
    assert "rows=2" in err
    assert "elapsed_ms=" in err


def test_query_logging_connector_truncates_long_sql(capsys):
    from dqdiff.connectors.fake import FakeConnector
    from dqdiff.runtime.query_log import QueryLoggingConnector

    fake = FakeConnector({"t": pa.table({"id": [1]})})
    connector = QueryLoggingConnector(fake, "source", max_sql_chars=20)

    connector.execute_arrow("SELECT id, id, id, id, id, id, id, id, id, id FROM t").read_all()

    err = capsys.readouterr().err
    assert "truncated" in err
    assert "10 id" not in err


def test_query_logging_connector_logs_scan_by_keys(capsys):
    from dqdiff.config.models import SourceRef
    from dqdiff.connectors.fake import FakeConnector
    from dqdiff.runtime.query_log import QueryLoggingConnector

    fake = FakeConnector({"t": pa.table({"id": [1, 2], "name": ["a", "b"]})})
    connector = QueryLoggingConnector(fake, "destination")

    table = connector.scan_by_keys(
        SourceRef(connection="fake", table="t"),
        ["id"],
        pa.table({"id": [1]}),
        ["name"],
    ).read_all()

    assert table.num_rows == 1
    err = capsys.readouterr().err
    assert "[query] destination scan_by_keys start" in err
    assert "keys=1" in err
    assert "rows=1" in err


def test_query_logging_connector_redacts_query_refs_and_errors(capsys):
    from dqdiff.config.models import SourceRef
    from dqdiff.connectors.fake import FakeConnector
    from dqdiff.runtime.query_log import QueryLoggingConnector

    class FailingConnector(FakeConnector):
        def execute_arrow(self, sql):
            raise ValueError("secret leaked")

    connector = QueryLoggingConnector(FailingConnector({}), "source", {"password": "secret"})
    connector.list_partitions(SourceRef(connection="fake", query="SELECT 'secret'"))
    with pytest.raises(ValueError):
        connector.execute_arrow("SELECT 1")

    err = capsys.readouterr().err
    assert "secret" not in err
    assert "[query] source list_partitions table=SELECT '***'" in err
    assert "error=*** leaked" in err
