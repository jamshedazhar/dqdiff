from dqdiff.connectors.mysql.dialect import MySQLDialect
from dqdiff.dialects.duckdb import DuckDBDialect


def test_duckdb_literal_escapes_quotes_but_preserves_backslashes():
    assert DuckDBDialect().literal("O'Reilly\\path") == "'O''Reilly\\path'"


def test_mysql_literal_escapes_backslashes_and_quotes():
    assert MySQLDialect().literal("O'Reilly\\path") == "'O''Reilly\\\\path'"


def test_literal_renders_none_and_booleans():
    dialect = DuckDBDialect()

    assert dialect.literal(None) == "NULL"
    assert dialect.literal(True) == "1"
    assert dialect.literal(False) == "0"
