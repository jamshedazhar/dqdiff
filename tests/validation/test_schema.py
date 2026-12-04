import pyarrow as pa
import pytest


def test_type_mapping_covers_every_supported_scalar():
    from e2e_lib.schema import column_specs

    schema = pa.schema(
        [
            pa.field("i64", pa.int64()),
            pa.field("i32", pa.int32()),
            pa.field("i16", pa.int16()),
            pa.field("i8", pa.int8()),
            pa.field("flag", pa.bool_()),
            pa.field("f64", pa.float64()),
            pa.field("dec", pa.decimal128(38, 9)),
            pa.field("s", pa.string()),
            pa.field("b", pa.binary()),
            pa.field("d", pa.date32()),
            pa.field("ts", pa.timestamp("us")),
        ]
    )

    specs = {spec.name: spec for spec in column_specs(schema)}

    assert specs["i8"].maxcompute_type == "TINYINT"
    assert specs["i8"].mssql_type == "TINYINT"
    assert specs["flag"].mssql_type == "BIT"
    assert specs["b"].paimon_type == "BYTES"
    assert specs["ts"].maxcompute_type == "TIMESTAMP"
    assert "TIMESTAMP" in specs["ts"].iceberg_type
    assert "DECIMAL(38,9)" in specs["dec"].hive_type


def test_nested_types_are_rejected():
    from e2e_lib.schema import column_specs

    with pytest.raises(Exception, match="unsupported"):
        column_specs(pa.schema([pa.field("nested", pa.list_(pa.int64()))]))


def test_ddl_builders_use_engine_types():
    from e2e_lib.schema import maxcompute_create_table_sql, mssql_create_table_sql, paimon_create_table_sql

    schema = pa.schema([pa.field("id", pa.int64()), pa.field("amount", pa.decimal128(38, 9))])

    assert "BIGINT" in maxcompute_create_table_sql("t", schema)
    assert "DECIMAL(38,9)" in maxcompute_create_table_sql("t", schema)
    assert "BIGINT" in mssql_create_table_sql("t", schema)
    assert "DECIMAL(38,9)" in mssql_create_table_sql("t", schema)
    assert "BIGINT" in paimon_create_table_sql("t", schema)
