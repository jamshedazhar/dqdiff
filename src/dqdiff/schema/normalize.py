import re
from collections.abc import Sequence
from dataclasses import dataclass

from dqdiff.connectors.base import ColumnInfo
from dqdiff.errors import UnsupportedTypeError

COMPLEX_TYPES = ("STRUCT", "LIST", "MAP", "ARRAY", "UNION")
ALIASES = {
    "STRING": "VARCHAR",
    "TEXT": "VARCHAR",
    "NTEXT": "VARCHAR",
    "NVARCHAR": "VARCHAR",
    "NCHAR": "VARCHAR",
    "CLOB": "VARCHAR",
    "NCLOB": "VARCHAR",
    "CHARACTER VARYING": "VARCHAR",
    "UUID": "VARCHAR",
    "UNIQUEIDENTIFIER": "VARCHAR",
    "INT": "INTEGER",
    "INT4": "INTEGER",
    "INT64": "BIGINT",
    "INT32": "INTEGER",
    "INT16": "SMALLINT",
    "INT8": "TINYINT",
    "UINT64": "UBIGINT",
    "UINT32": "UINTEGER",
    "UINT16": "USMALLINT",
    "UINT8": "UTINYINT",
    "DATETIME": "TIMESTAMP",
    "DATETIME2": "TIMESTAMP",
    "SMALLDATETIME": "TIMESTAMP",
    "DATETIMEOFFSET": "TIMESTAMP",
    "DATE32": "DATE",
    "DATE64": "DATE",
    "BOOL": "BOOLEAN",
    "BIT": "BOOLEAN",
    "BINARY": "BLOB",
    "VARBINARY": "BLOB",
    "BYTEA": "BLOB",
    "IMAGE": "BLOB",
    "MEDIUMINT": "INTEGER",
    "YEAR": "INTEGER",
    "FLOAT4": "FLOAT",
    "FLOAT8": "DOUBLE",
    "BINARY_FLOAT": "FLOAT",
    "BINARY_DOUBLE": "DOUBLE",
}


@dataclass(frozen=True)
class LogicalColumn:
    name: str
    type_name: str
    nullable: bool = True
    physical_name: str | None = None
    source_name: str | None = None

    @property
    def physical(self) -> str:
        return self.physical_name or self.name


def normalize_type(type_name: str) -> str:
    normalized = re.sub(r"\s+", " ", type_name.strip().upper())
    if normalized.startswith(COMPLEX_TYPES):
        raise UnsupportedTypeError(f"unsupported complex type: {type_name}")
    if normalized.startswith("DECIMAL128"):
        normalized = normalized.replace("DECIMAL128", "DECIMAL")
    if normalized.startswith("NUMERIC"):
        normalized = normalized.replace("NUMERIC", "DECIMAL", 1)
    if normalized.startswith("DECIMAL"):
        return re.sub(r"\s+", "", normalized)
    if normalized.startswith("TIMESTAMP"):
        return "TIMESTAMP"
    return ALIASES.get(normalized, normalized)


def physical_name(columns: Sequence[ColumnInfo | LogicalColumn] | None, name: str) -> str:
    for column in columns or ():
        if column.name == name:
            return column.physical
    return name


def normalize_columns(
    columns: list[ColumnInfo],
    rename: dict[str, str] | None = None,
) -> list[LogicalColumn]:
    rename = rename or {}
    return [
        LogicalColumn(
            name=rename.get(column.name, column.name),
            type_name=normalize_type(column.type_name),
            nullable=column.nullable,
            physical_name=column.physical,
            source_name=column.name,
        )
        for column in columns
    ]
