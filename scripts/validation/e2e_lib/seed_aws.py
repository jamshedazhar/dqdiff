import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from e2e_lib.benchmark import CleanupStat, SeedStat
from e2e_lib.config import AwsConfig
from e2e_lib.datasets import TableSource
from e2e_lib.schema import column_specs, hive_table_columns


@dataclass(frozen=True)
class AwsNames:
    hive_database: str
    iceberg_namespace: str
    s3_prefix: str


def aws_names(config: AwsConfig, run_id: str) -> AwsNames:
    return AwsNames(
        hive_database=f"{config.hive_database_prefix}_{run_id}_hive",
        iceberg_namespace=f"{config.iceberg_namespace_prefix}_{run_id}_iceberg",
        s3_prefix=config.s3_prefix,
    )


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def hive_table_input(database: str, table: str, schema: pa.Schema, location: str) -> dict[str, Any]:
    del database
    return {
        "Name": table,
        "StorageDescriptor": {
            "Columns": hive_table_columns(schema),
            "Location": location,
            "InputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
            "OutputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
            "SerdeInfo": {
                "SerializationLibrary": "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe",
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
    }


def iceberg_create_table_sql(table: str, schema: pa.Schema, location: str) -> str:
    columns = ", ".join(f'"{spec.name}" {spec.iceberg_type}' for spec in column_specs(schema))
    return f"CREATE TABLE {table} ({columns}) WITH ('location' = {_literal(location)})"


class AwsSeeder:
    def __init__(self, config: AwsConfig, run_id: str, session: Any | None = None) -> None:
        import boto3

        self.config = config
        self.run_id = run_id
        self.names = aws_names(config, run_id)
        self.session = session or boto3.Session(region_name=config.region)
        self.s3 = self.session.client("s3")
        self.glue = self.session.client("glue")
        self._hive_tables: set[str] = set()
        self._iceberg_tables: set[str] = set()

    def prepare(self) -> None:
        for database in (self.names.hive_database, self.names.iceberg_namespace):
            try:
                self.glue.create_database(DatabaseInput={"Name": database})
            except Exception as exc:
                if "AlreadyExists" not in str(exc):
                    raise

    def _bucket_prefix(self, kind: str, table: str) -> str:
        return f"{self.names.s3_prefix}/{self.run_id}/{kind}/{table}/"

    def seed_hive(self, table: str, source: TableSource) -> SeedStat:
        started = time.perf_counter()
        prefix = self._bucket_prefix("hive", table)
        location = f"s3://{self.config.bucket}/{prefix}"
        with tempfile.TemporaryDirectory(prefix="dqdiff-hive-") as directory:
            path = Path(directory) / f"{table}.parquet"
            try:
                with pq.ParquetWriter(path, source.schema, compression="zstd") as writer:
                    for batch in source.batches():
                        writer.write_batch(batch)
                self.s3.upload_file(str(path), self.config.bucket, f"{prefix}{table}.parquet")
                self.glue.create_table(
                    DatabaseName=self.names.hive_database,
                    TableInput=hive_table_input(self.names.hive_database, table, source.schema, location),
                )
                self.glue.get_table(DatabaseName=self.names.hive_database, Name=table)
                self._hive_tables.add(table)
                return SeedStat(
                    system="glue_hive",
                    table=table,
                    rows=source.rows,
                    bytes_written=path.stat().st_size,
                    duration_ms=int((time.perf_counter() - started) * 1000),
                    status="ok",
                )
            except Exception as exc:
                return SeedStat(
                    system="glue_hive",
                    table=table,
                    rows=0,
                    bytes_written=0,
                    duration_ms=int((time.perf_counter() - started) * 1000),
                    status="error",
                    error=str(exc),
                )

    def _iceberg_qualified(self, table: str) -> str:
        return f'glue_ice."{self.names.iceberg_namespace}"."{table}"'

    def _attach_iceberg(self) -> duckdb.DuckDBPyConnection:
        connection = duckdb.connect()
        try:
            connection.execute("LOAD iceberg").fetchall()
            connection.execute(
                "CREATE OR REPLACE SECRET s3 (TYPE S3, PROVIDER credential_chain, "
                f"REGION {_literal(self.config.region)})"
            ).fetchall()
            account = self.config.account_id or ":"
            connection.execute(
                f"ATTACH {_literal(account)} AS glue_ice (TYPE iceberg, ENDPOINT_TYPE 'GLUE', SECRET s3)"
            ).fetchall()
        except Exception:
            connection.close()
            raise
        return connection

    def seed_iceberg(self, table: str, source: TableSource) -> SeedStat:
        started = time.perf_counter()
        connection = None
        qualified = self._iceberg_qualified(table)
        try:
            prefix = self._bucket_prefix("iceberg", table)
            location = f"s3://{self.config.bucket}/{prefix}"
            connection = self._attach_iceberg()
            connection.execute(iceberg_create_table_sql(qualified, source.schema, location)).fetchall()
            for index, batch in enumerate(source.batches()):
                view = f"__dqdiff_batch_{index}"
                connection.register(view, pa.Table.from_batches([batch]))
                try:
                    connection.execute(f"INSERT INTO {qualified} SELECT * FROM {view}").fetchall()
                finally:
                    connection.unregister(view)
            rows = int(connection.execute(f"SELECT count(*) FROM {qualified}").fetchall()[0][0])
            if rows != source.rows:
                raise ValueError(f"iceberg row count {rows} != expected {source.rows}")
            self._iceberg_tables.add(table)
            return SeedStat(
                system="glue_iceberg",
                table=table,
                rows=rows,
                bytes_written=0,
                duration_ms=int((time.perf_counter() - started) * 1000),
                status="ok",
            )
        except Exception as exc:
            return SeedStat(
                system="glue_iceberg",
                table=table,
                rows=0,
                bytes_written=0,
                duration_ms=int((time.perf_counter() - started) * 1000),
                status="error",
                error=str(exc),
            )
        finally:
            if connection is not None:
                connection.close()

    def _record(self, stats: list[CleanupStat], resource: str, action: str, operation: Any) -> None:
        try:
            operation()
            stats.append(CleanupStat(resource, action, "ok"))
        except Exception as exc:
            stats.append(CleanupStat(resource, action, "failed", str(exc)))

    def cleanup(self) -> list[CleanupStat]:
        stats: list[CleanupStat] = []
        if self._iceberg_tables:

            def drop_iceberg() -> None:
                connection = self._attach_iceberg()
                try:
                    for table in sorted(self._iceberg_tables):
                        connection.execute(f"DROP TABLE IF EXISTS {self._iceberg_qualified(table)}").fetchall()
                    connection.execute(
                        f'DROP SCHEMA IF EXISTS glue_ice."{self.names.iceberg_namespace}" CASCADE'
                    ).fetchall()
                finally:
                    connection.close()

            self._record(stats, f"{self.names.iceberg_namespace}_iceberg", "drop_schema", drop_iceberg)
        for table in sorted(self._hive_tables):
            self._record(
                stats,
                f"{self.names.hive_database}.{table}",
                "drop_table",
                lambda table=table: self.glue.delete_table(DatabaseName=self.names.hive_database, Name=table),
            )
        self._record(
            stats,
            f"{self.names.hive_database}_hive",
            "drop_database",
            lambda: self.glue.delete_database(Name=self.names.hive_database),
        )

        def delete_prefix() -> None:
            paginator = self.s3.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=self.config.bucket, Prefix=f"{self.names.s3_prefix}/{self.run_id}/"):
                objects = [{"Key": item["Key"]} for item in page.get("Contents", [])]
                if objects:
                    self.s3.delete_objects(Bucket=self.config.bucket, Delete={"Objects": objects})

        self._record(stats, f"{self.names.s3_prefix}/{self.run_id}", "delete_s3_prefix", delete_prefix)
        return stats
