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


class FakePaginator:
    def paginate(self, **kwargs):
        return []


class FakeS3:
    def __init__(self):
        self.headed = []
        self.puts = []
        self.deleted_objects = []
        self.uploads = []

    def get_paginator(self, name):
        return FakePaginator()

    def head_bucket(self, Bucket):
        self.headed.append(Bucket)

    def put_object(self, Bucket, Key, Body):
        self.puts.append((Bucket, Key))

    def delete_object(self, Bucket, Key):
        self.deleted_objects.append((Bucket, Key))

    def upload_file(self, Filename, Bucket, Key):
        self.uploads.append((Bucket, Key))

    def delete_objects(self, **kwargs):
        return {}


class FakeGlue:
    def __init__(self):
        self.databases = []
        self.deleted = []

    def get_databases(self):
        return {"DatabaseList": [{"Name": name} for name in self.databases]}

    def create_database(self, DatabaseInput):
        self.databases.append(DatabaseInput["Name"])

    def create_table(self, DatabaseName, TableInput):
        self.tables = getattr(self, "tables", {})
        self.tables[TableInput["Name"]] = TableInput

    def get_table(self, DatabaseName, Name):
        return {"Table": getattr(self, "tables", {})[Name]}

    def delete_table(self, DatabaseName, Name):
        getattr(self, "tables", {}).pop(Name, None)

    def delete_database(self, Name):
        if Name not in self.databases:
            raise RuntimeError("EntityNotFound")
        self.databases.remove(Name)
        self.deleted.append(Name)


class FakeSession:
    def __init__(self):
        self.s3 = FakeS3()
        self.glue = FakeGlue()

    def client(self, name):
        return self.s3 if name == "s3" else self.glue


def test_seed_hive_uses_actual_parquet_row_count():
    import pyarrow as pa
    from e2e_lib.config import AwsConfig
    from e2e_lib.datasets import TableSource
    from e2e_lib.seed_aws import AwsSeeder

    session = FakeSession()
    seeder = AwsSeeder(AwsConfig(region="ap-southeast-1", bucket="b", account_id="123"), "run_1", session=session)
    seeder.prepare()
    source = TableSource(
        name="e2e_t",
        schema=pa.schema([pa.field("id", pa.int64())]),
        rows=5,
        batches=lambda: iter([pa.record_batch({"id": [1, 2]})]),
    )

    stat = seeder.seed_hive("e2e_t", source)

    assert stat.status == "error"
    assert "row count" in stat.error


def test_seed_hive_smoke_reads_uploaded_table(monkeypatch):
    import pyarrow as pa
    from e2e_lib.config import AwsConfig
    from e2e_lib.datasets import TableSource
    from e2e_lib.seed_aws import AwsSeeder

    session = FakeSession()
    seeder = AwsSeeder(AwsConfig(region="ap-southeast-1", bucket="b", account_id="123"), "run_1", session=session)
    seeder.prepare()
    source = TableSource(
        name="e2e_t",
        schema=pa.schema([pa.field("id", pa.int64())]),
        rows=2,
        batches=lambda: iter([pa.record_batch({"id": [1, 2]})]),
    )
    monkeypatch.setattr(AwsSeeder, "_hive_count", lambda self, table: 2)

    stat = seeder.seed_hive("e2e_t", source, verify_read=True)

    assert stat.status == "ok"
    assert stat.rows == 2


def test_aws_preflight_checks_bucket_and_writability():
    from e2e_lib.config import AwsConfig
    from e2e_lib.seed_aws import AwsSeeder

    session = FakeSession()
    seeder = AwsSeeder(AwsConfig(region="ap-southeast-1", bucket="b", account_id="123"), "run_1", session=session)

    seeder.preflight()

    assert session.s3.headed == ["b"]
    assert session.s3.puts
    assert session.s3.deleted_objects == session.s3.puts


def test_cleanup_drops_iceberg_namespace_even_without_tables():
    from e2e_lib.config import AwsConfig
    from e2e_lib.seed_aws import AwsSeeder

    session = FakeSession()
    seeder = AwsSeeder(AwsConfig(region="ap-southeast-1", bucket="b", account_id="123"), "run_1", session=session)
    seeder.prepare()

    stats = seeder.cleanup()

    assert seeder.names.iceberg_namespace in session.glue.deleted
    assert seeder.names.hive_database in session.glue.deleted
    assert all(stat.status == "ok" for stat in stats)
