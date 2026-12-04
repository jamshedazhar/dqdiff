import time
from typing import Any

import pyarrow as pa

from dqdiff.security.redact import redact_text
from e2e_lib.benchmark import CleanupStat, SeedStat
from e2e_lib.config import ConfigError, DlfConfig
from e2e_lib.datasets import TableSource
from e2e_lib.schema import paimon_create_table_sql


def _relation_table(result: Any) -> pa.Table:
    if hasattr(result, "to_arrow_table"):
        return result.to_arrow_table()
    if isinstance(result, pa.Table):
        return result
    if isinstance(result, list):
        return pa.Table.from_batches(result)
    return pa.Table.from_batches(list(result))


class PaimonSeeder:
    def __init__(
        self,
        config: DlfConfig,
        credentials: dict[str, str],
        run_id: str,
        catalog_options: dict[str, str] | None = None,
    ) -> None:
        self.config = config
        self.credentials = credentials
        self.run_id = run_id
        self.catalog_options = catalog_options
        self._context = None

    @property
    def database(self) -> str:
        return f"dqdiff_e2e_{self.run_id}"

    def _error_text(self, error: object) -> str:
        secrets = {
            "credentials": self.credentials,
            "catalog": self.config.catalog,
            "options": self.catalog_options or {},
        }
        return redact_text(str(error), secrets)

    def _options(self) -> dict[str, str]:
        if self.catalog_options is not None:
            return self.catalog_options
        options = {
            "metastore": "rest",
            "uri": self.config.endpoint,
            "warehouse": self.config.catalog,
            "token.provider": "dlf",
            "dlf.region": self.config.region,
        }
        if self.credentials.get("access_key_id"):
            options["dlf.access-key-id"] = self.credentials["access_key_id"]
        if self.credentials.get("access_key_secret"):
            options["dlf.access-key-secret"] = self.credentials["access_key_secret"]
        if self.config.oss_endpoint:
            options["dlf.oss-endpoint"] = self.config.oss_endpoint
        return options

    def _ensure_context(self):
        if self._context is None:
            from pypaimon_rust.datafusion import SQLContext

            context = SQLContext()
            context.register_catalog("paimon", self._options())
            context.set_current_catalog("paimon")
            self._context = context
        return self._context

    def preflight(self) -> None:
        context = self._ensure_context()
        try:
            context.sql("SHOW DATABASES")
        except Exception as exc:
            raise ConfigError(f"Paimon catalog {self.config.catalog!r} is not accessible: {exc}") from exc

    def prepare(self) -> None:
        context = self._ensure_context()
        context.sql(f'CREATE DATABASE "{self.database}"')
        context.set_current_database(self.database)

    def seed(self, table: str, source: TableSource) -> SeedStat:
        started = time.perf_counter()
        context = self._ensure_context()
        try:
            context.set_current_database(self.database)
            context.sql(paimon_create_table_sql(table, source.schema))
            for index, batch in enumerate(source.batches()):
                view = f"__dqdiff_{table}_{index}"
                context.register_batch(view, batch)
                context.sql(f'INSERT INTO "{table}" SELECT * FROM "{view}"')
            count = int(_relation_table(context.sql(f'SELECT count(*) AS n FROM "{table}"'))["n"][0].as_py())
            if count != source.rows:
                raise ValueError(f"paimon row count {count} != expected {source.rows}")
            return SeedStat(
                system="dlf_paimon",
                table=table,
                rows=count,
                bytes_written=0,
                duration_ms=int((time.perf_counter() - started) * 1000),
                status="ok",
            )
        except Exception as exc:
            return SeedStat(
                system="dlf_paimon",
                table=table,
                rows=0,
                bytes_written=0,
                duration_ms=int((time.perf_counter() - started) * 1000),
                status="error",
                error=self._error_text(exc),
            )

    def _sdk_drop_database(self) -> None:
        from alibabacloud_dlfnext20250310.client import Client
        from alibabacloud_tea_openapi import models as open_api_models

        client = Client(
            open_api_models.Config(
                access_key_id=self.credentials.get("access_key_id", ""),
                access_key_secret=self.credentials.get("access_key_secret", ""),
                region_id=self.config.region,
                endpoint=self.config.endpoint,
            )
        )
        client.drop_database(self.config.catalog, self.database)

    def cleanup(self) -> list[CleanupStat]:
        if self._context is None:
            return []
        try:
            self._context.sql(f'DROP DATABASE "{self.database}" CASCADE')
            return [CleanupStat(f"{self.database}_paimon", "drop_database", "ok")]
        except Exception as exc:
            try:
                self._sdk_drop_database()
                return [CleanupStat(f"{self.database}_paimon", "drop_database", "ok")]
            except Exception as fallback_exc:
                return [
                    CleanupStat(
                        f"{self.database}_paimon",
                        "drop_database",
                        "failed",
                        self._error_text(f"{exc}; fallback: {fallback_exc}"),
                    )
                ]
        finally:
            self._context = None
