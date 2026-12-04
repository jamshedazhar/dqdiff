from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class ConnectorSpec:
    name: str
    dialect: str
    extra: str
    modules: tuple[str, ...] = ()
    extensions: tuple[str, ...] = ()

    def status(self, extensions: set[str], has_module: Callable[[str], bool]) -> str:
        module_ready = all(has_module(module) for module in self.modules)
        extension_ready = all(extension in extensions for extension in self.extensions)
        return "ready" if module_ready and extension_ready else "not installed"

    def hint(self) -> str:
        if self.extensions and not self.modules:
            return "INSTALL " + ", ".join(self.extensions) + ";"
        return f'pip install "dqdiff[{self.extra}]"'


CONNECTORS = (
    ConnectorSpec("glue_hive", "duckdb", "glue", extensions=("glue",)),
    ConnectorSpec("glue_iceberg", "duckdb", "iceberg", extensions=("iceberg",)),
    ConnectorSpec("maxcompute", "maxcompute", "maxcompute", modules=("odps",)),
    ConnectorSpec(
        "paimon",
        "paimon",
        "paimon",
        modules=("pypaimon_rust", "alibabacloud_dlfnext20250310"),
        extensions=(),
    ),
    ConnectorSpec("mssql", "tsql", "mssql", extensions=("mssql",)),
    ConnectorSpec("oracle", "oracle", "oracle", modules=("oracledb",)),
    ConnectorSpec("postgres", "postgres", "postgres", extensions=("postgres",)),
    ConnectorSpec("mysql", "mysql", "mysql", extensions=("mysql",)),
)


def connector_rows(
    extensions: set[str],
    has_module: Callable[[str], bool],
) -> list[tuple[str, str, str, str]]:
    return [
        (
            spec.name,
            spec.dialect,
            spec.status(extensions, has_module),
            "" if spec.status(extensions, has_module) == "ready" else spec.hint(),
        )
        for spec in CONNECTORS
    ]
