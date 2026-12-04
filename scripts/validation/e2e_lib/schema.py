from dataclasses import dataclass

import pyarrow as pa

from dqdiff.errors import UnsupportedTypeError


@dataclass(frozen=True)
class ColumnSpec:
    name: str
    arrow_type: pa.DataType
    hive_type: str
    iceberg_type: str
    paimon_type: str
    maxcompute_type: str
    mssql_type: str


def _decimal_type(arrow_type: pa.Decimal128Type) -> str:
    return f"DECIMAL({arrow_type.precision},{arrow_type.scale})"


def column_specs(schema: pa.Schema) -> list[ColumnSpec]:
    specs = []
    for field in schema:
        arrow_type = field.type
        if pa.types.is_int64(arrow_type):
            spec = ("bigint", "BIGINT", "BIGINT", "BIGINT", "BIGINT")
        elif pa.types.is_int32(arrow_type):
            spec = ("int", "INT", "INT", "INT", "INT")
        elif pa.types.is_int16(arrow_type):
            spec = ("smallint", "SMALLINT", "SMALLINT", "SMALLINT", "SMALLINT")
        elif pa.types.is_int8(arrow_type):
            spec = ("tinyint", "TINYINT", "TINYINT", "TINYINT", "TINYINT")
        elif pa.types.is_boolean(arrow_type):
            spec = ("boolean", "BOOLEAN", "BOOLEAN", "BOOLEAN", "BIT")
        elif pa.types.is_float32(arrow_type):
            spec = ("float", "FLOAT", "FLOAT", "FLOAT", "REAL")
        elif pa.types.is_float64(arrow_type):
            spec = ("double", "DOUBLE", "DOUBLE", "DOUBLE", "FLOAT")
        elif pa.types.is_decimal(arrow_type):
            decimal = _decimal_type(arrow_type)
            spec = (decimal, decimal, decimal, decimal, decimal)
        elif pa.types.is_string(arrow_type) or pa.types.is_large_string(arrow_type):
            spec = ("string", "VARCHAR", "STRING", "STRING", "NVARCHAR(MAX)")
        elif pa.types.is_binary(arrow_type) or pa.types.is_large_binary(arrow_type):
            spec = ("binary", "BINARY", "BYTES", "BINARY", "VARBINARY(MAX)")
        elif pa.types.is_date32(arrow_type):
            spec = ("date", "DATE", "DATE", "DATE", "DATE")
        elif pa.types.is_timestamp(arrow_type):
            spec = ("timestamp", "TIMESTAMP", "TIMESTAMP(6)", "TIMESTAMP", "DATETIME2(6)")
        else:
            raise UnsupportedTypeError(f"unsupported Arrow type: {arrow_type}")
        specs.append(
            ColumnSpec(
                name=field.name,
                arrow_type=arrow_type,
                hive_type=spec[0],
                iceberg_type=spec[1],
                paimon_type=spec[2],
                maxcompute_type=spec[3],
                mssql_type=spec[4],
            )
        )
    return specs


def _columns(schema: pa.Schema, attribute: str) -> str:
    return ", ".join(f'"{spec.name}" {getattr(spec, attribute)}' for spec in column_specs(schema))


def duckdb_create_table_sql(table: str, schema: pa.Schema) -> str:
    types = {
        "bigint": "BIGINT",
        "int": "INTEGER",
        "smallint": "SMALLINT",
        "tinyint": "TINYINT",
        "boolean": "BOOLEAN",
        "float": "FLOAT",
        "double": "DOUBLE",
        "string": "VARCHAR",
        "binary": "BLOB",
        "date": "DATE",
        "timestamp": "TIMESTAMP",
    }
    columns = []
    for spec in column_specs(schema):
        hive_type = spec.hive_type.lower()
        if hive_type.startswith("decimal"):
            type_name = hive_type.upper()
        else:
            type_name = types[hive_type]
        columns.append(f'"{spec.name}" {type_name}')
    return f'CREATE TABLE "{table}" ({", ".join(columns)})'


def hive_table_columns(schema: pa.Schema) -> list[dict[str, str]]:
    return [{"Name": spec.name, "Type": spec.hive_type.lower()} for spec in column_specs(schema)]


def paimon_create_table_sql(table: str, schema: pa.Schema) -> str:
    return f'CREATE TABLE "{table}" ({_columns(schema, "paimon_type")})'


def maxcompute_create_table_sql(table: str, schema: pa.Schema) -> str:
    columns = ", ".join(f"`{spec.name}` {spec.maxcompute_type}" for spec in column_specs(schema))
    return f"CREATE TABLE `{table}` ({columns})"


def mssql_create_table_sql(table: str, schema: pa.Schema) -> str:
    columns = ", ".join(f"[{spec.name}] {spec.mssql_type}" for spec in column_specs(schema))
    return f"CREATE TABLE [{table}] ({columns})"


def mssql_staging_create_table_sql(table: str, schema: pa.Schema) -> str:
    columns = ", ".join(f"[{field.name}] NVARCHAR(MAX)" for field in schema)
    return f"CREATE TABLE [{table}] ({columns})"
