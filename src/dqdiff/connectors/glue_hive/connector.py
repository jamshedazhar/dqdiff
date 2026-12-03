import duckdb

from dqdiff.config.models import ConnectionConfig
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase


class GlueHiveConnector(DuckDBCatalogBase):
    default_alias = "glue"

    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        super().__init__(connection, secrets)

    def _prepare(self, connection: duckdb.DuckDBPyConnection) -> None:
        connection.execute("LOAD glue")
        self._create_secret(connection)

    def _create_secret(self, connection: duckdb.DuckDBPyConnection) -> None:
        region = self.config.options.get("region")
        suffix = f", REGION '{region}'" if region else ""
        connection.execute(
            f"CREATE OR REPLACE SECRET s3 (TYPE S3, PROVIDER credential_chain{suffix})"
        )

    def attach_sql(self) -> str:
        return f"ATTACH ':' AS \"{self.catalog_alias}\" (TYPE glue, READ_ONLY true)"
