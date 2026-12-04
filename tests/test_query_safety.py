from pathlib import Path

import pytest
import yaml

from dqdiff.config.loader import load_mapping
from dqdiff.errors import MappingValidationError
from dqdiff.security.query import validate_predicate, validate_read_query


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 1",
        "select * from sales.orders where dt = '2026-12-01'",
        "WITH recent AS (SELECT * FROM orders) SELECT * FROM recent",
        "SELECT 'drop table x' AS harmless",
    ],
)
def test_accepts_read_only_queries(sql):
    validate_read_query(sql)


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM orders",
        "UPDATE orders SET x = 1",
        "DROP TABLE orders",
        "SELECT 1; DROP TABLE orders",
        "SELECT * FROM orders ORDER BY id",
        "SELECT * FROM orders LIMIT 10",
        "SELECT * FROM orders -- comment\n; DROP TABLE orders",
        "SELECT '--' AS a; DROP TABLE orders",
        "SELECT '/*' AS a; DROP TABLE orders; SELECT '*/' AS b",
        "SELECT 1 /*!50000 ; DROP TABLE orders */",
        "SELECT * INTO backup FROM orders",
        "SELECT * INTO OUTFILE '/tmp/x' FROM orders",
        "SELECT * FROM orders FOR UPDATE",
        "EXPORT DATABASE '/tmp/x'",
        "IMPORT DATABASE '/tmp/x'",
        "CHECKPOINT",
    ],
)
def test_rejects_unsafe_queries(sql):
    with pytest.raises(MappingValidationError):
        validate_read_query(sql)


def test_single_chunk_allows_order_and_limit():
    validate_read_query("SELECT * FROM orders ORDER BY id LIMIT 10", single_chunk=True)


def test_where_rejects_statement_chaining():
    validate_predicate("dt = '2026-12-01'")
    validate_predicate("note = 'drop table x'")

    for sql in (
        "1 = 1; DROP TABLE orders",
        "dt = '--' OR 1=1; DROP TABLE orders",
        "1=1) UNION SELECT * FROM secrets --",
        "1=1 /*!50000 OR 1=1 */",
        "1=1 #",
    ):
        with pytest.raises(MappingValidationError):
            validate_predicate(sql)


def test_mapping_loader_rejects_unsafe_query(tmp_path: Path):
    path = tmp_path / "mapping.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "connections": {"src": {"type": "fake"}, "dst": {"type": "fake"}},
                "tables": [
                    {
                        "name": "orders",
                        "source": {"connection": "src", "query": "DELETE FROM orders"},
                        "destination": {"connection": "dst", "table": "orders"},
                        "key": "id",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(MappingValidationError, match=r"SELECT|forbidden"):
        load_mapping(path)


def test_rejects_backslash_escape_ambiguity():
    with pytest.raises(MappingValidationError):
        validate_predicate("x = 'a\\' OR 1=1) --'")
    with pytest.raises(MappingValidationError):
        validate_read_query("SELECT * FROM t WHERE x = 'a\\'; DROP TABLE t; --'")


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT dblink_exec('dbname=other', 'DROP TABLE x')",
        "SELECT pg_read_file('/etc/passwd')",
        "SELECT read_text('/etc/passwd')",
        "SELECT utl_http.request('http://example.com')",
        "SELECT * FROM OPENROWSET('x', 'y', 'z')",
    ],
)
def test_rejects_dangerous_query_functions(sql):
    with pytest.raises(MappingValidationError):
        validate_read_query(sql)
