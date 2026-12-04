def test_aws_names_keep_hive_and_iceberg_separate():
    from e2e_lib.config import AwsConfig
    from e2e_lib.seed_aws import aws_names

    names = aws_names(AwsConfig(region="ap-southeast-1", bucket="b", account_id="123", s3_prefix="dqdiff-e2e"), "r1")

    assert names.hive_database == "dqdiff_e2e_r1_hive"
    assert names.iceberg_namespace == "dqdiff_e2e_r1_iceberg"
    assert names.hive_database != names.iceberg_namespace


def test_hive_table_input_uses_parquet_and_expected_columns():
    import pyarrow as pa

    from e2e_lib.seed_aws import hive_table_input

    spec = hive_table_input("db", "t", pa.schema([pa.field("id", pa.int64())]), "s3://bucket/path/")

    assert spec["Name"] == "t"
    assert spec["StorageDescriptor"]["Location"] == "s3://bucket/path/"
    assert spec["StorageDescriptor"]["Columns"] == [{"Name": "id", "Type": "bigint"}]
    assert spec["Parameters"]["classification"] == "parquet"


def test_iceberg_create_sql_requires_location():
    import pyarrow as pa

    from e2e_lib.seed_aws import iceberg_create_table_sql

    sql = iceberg_create_table_sql('"db"."t"', pa.schema([pa.field("id", pa.int64())]), "s3://bucket/path/")

    assert "CREATE TABLE" in sql
    assert "location" in sql
    assert "s3://bucket/path/" in sql
