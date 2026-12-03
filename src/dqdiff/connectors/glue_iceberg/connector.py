import duckdb

from dqdiff.config.models import ConnectionConfig
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase


class GlueIcebergConnector(DuckDBCatalogBase):
    default_alias = "glue_iceberg"

    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        super().__init__(connection, secrets)

    def _prepare(self, connection: duckdb.DuckDBPyConnection) -> None:
        connection.execute("LOAD iceberg")
        region = self.config.options.get("region")
        suffix = f", REGION '{region}'" if region else ""
        connection.execute(
            f"CREATE OR REPLACE SECRET s3 (TYPE S3, PROVIDER credential_chain{suffix})"
        )

    def attach_sql(self) -> str:
        account = self.config.options.get("account_id", "")
        return (
            f"ATTACH '{account}' AS \"{self.catalog_alias}\" "
            f"(TYPE iceberg, ENDPOINT_TYPE 'glue', SECRET s3, READ_ONLY true)"
        )
