import duckdb

from dqdiff.config.models import ConnectionConfig
from dqdiff.connectors.duckdb_base import DuckDBCatalogBase


class GlueHiveConnector(DuckDBCatalogBase):
    def __init__(self, connection: ConnectionConfig, secrets: dict[str, str]) -> None:
        super().__init__(connection, secrets)

    def _prepare(self, connection: duckdb.DuckDBPyConnection) -> None:
        connection.execute("LOAD glue")
        self._create_secret(connection)

    def _create_secret(self, connection: duckdb.DuckDBPyConnection) -> None:
        region = self.config.options.get("region")
        if region:
            connection.execute(
                f"CREATE OR REPLACE SECRET s3 (TYPE S3, PROVIDER credential_chain, "
                f"REGION '{region}')"
            )

    def attach_sql(self) -> str:
        alias = self.config.options.get("alias", "glue")
        return f"ATTACH ':' AS \"{alias}\" (TYPE glue, READ_ONLY true)"
