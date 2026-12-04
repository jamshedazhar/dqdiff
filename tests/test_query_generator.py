from dqdiff.config.models import SourceRef
from dqdiff.connectors.base import ColumnInfo
from dqdiff.dialects.duckdb import DuckDBDialect
from dqdiff.planner.chunks import Chunk, Predicate
from dqdiff.queries.generator import QueryGenerator


def columns():
    return [ColumnInfo("id", "INTEGER"), ColumnInfo("name", "VARCHAR"), ColumnInfo("dt", "DATE")]


def ref(table: str = "orders") -> SourceRef:
    return SourceRef(connection="fake", table=table, where="status = 'ok'")


def test_fingerprint_sql_for_table():
    sql = QueryGenerator().fingerprint_sql(
        ref(),
        DuckDBDialect(),
        columns(),
        ["id"],
        Chunk("c1", (Predicate("dt", "=", "2026-12-01"),)),
        "md5",
    )

    assert "__key" in sql
    assert "__hash" in sql
    assert 'FROM "orders"' in sql
    assert "\"dt\" = '2026-12-01'" in sql
    assert "status = 'ok'" in sql


def test_integer_predicates_emit_unquoted_literals():
    sql = QueryGenerator().fingerprint_sql(
        ref(),
        DuckDBDialect(),
        columns(),
        ["id"],
        Chunk("c1", (Predicate("id", ">=", "0"), Predicate("id", "<=", "99"))),
        "md5",
    )

    assert '"id" >= 0' in sql
    assert '"id" <= 99' in sql
    assert "\"id\" >= '0'" not in sql


def test_fingerprint_sql_qualifies_attached_catalog():
    source = SourceRef(connection="glue", database="sales", table="orders")

    sql = QueryGenerator().fingerprint_sql(
        source,
        DuckDBDialect(),
        columns(),
        ["id"],
        None,
        "md5",
        catalog="glue_cat",
    )

    assert 'FROM "glue_cat"."sales"."orders"' in sql


def test_fingerprint_sql_wraps_query_source():
    source = SourceRef(connection="fake", query="SELECT * FROM raw.orders")

    sql = QueryGenerator().fingerprint_sql(source, DuckDBDialect(), columns(), ["id"], None, "md5")

    assert "(SELECT * FROM raw.orders) AS __dqdiff_relation" in sql


def test_keyless_fingerprint_has_no_key():
    sql = QueryGenerator().fingerprint_sql(ref(), DuckDBDialect(), columns(), None, None, "md5")

    assert "__key" not in sql
    assert "__hash" in sql


def test_keyed_compare_sql():
    sql = QueryGenerator().keyed_compare_sql("left_keys", "right_keys")

    assert "FULL OUTER JOIN" in sql
    assert "right_only" in sql
    assert "left_only" in sql
    assert "different" in sql


def test_keyless_compare_sql():
    sql = QueryGenerator().keyless_compare_sql("left_rows", "right_rows")

    assert "GROUP BY" in sql
    assert "left_count" in sql
    assert "right_count" in sql


def test_segment_checksum_sql():
    fingerprint = QueryGenerator().fingerprint_sql(ref(), DuckDBDialect(), columns(), ["id"], None, "md5")

    sql = QueryGenerator().segment_checksum_sql(fingerprint, DuckDBDialect(), keyed=True)

    assert sql is not None
    assert "count(*)" in sql
    assert "sum(" in sql
    assert "__key" in sql


def test_fingerprint_sql_maps_logical_names_to_physical_columns():
    mapped = [
        ColumnInfo("customer_id", "INTEGER", physical_name="cust_id"),
        ColumnInfo("name", "VARCHAR"),
    ]

    sql = QueryGenerator().fingerprint_sql(
        ref(),
        DuckDBDialect(),
        mapped,
        ["customer_id"],
        Chunk("c1", (Predicate("customer_id", "=", "1"),)),
        "md5",
    )

    assert '"cust_id" AS "customer_id"' in sql
    assert '"cust_id" = 1' in sql


def test_predicate_literals_are_escaped():
    sql = QueryGenerator().fingerprint_sql(
        ref(table="people"),
        DuckDBDialect(),
        columns(),
        ["id"],
        Chunk("c1", (Predicate("name", "=", "O'Reilly"),)),
        "md5",
    )

    assert "'O''Reilly'" in sql
