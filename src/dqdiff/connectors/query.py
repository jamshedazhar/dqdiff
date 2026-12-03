from collections.abc import Sequence

import pyarrow as pa

from dqdiff.config.models import SourceRef
from dqdiff.connectors.base import ColumnInfo, Connector


def query_table_sql(
    ref: SourceRef,
    alias: str = "__dqdiff_query",
    as_keyword: bool = True,
) -> str:
    if ref.query is None:
        raise ValueError("query reference is required")
    separator = " AS " if as_keyword else " "
    return f"({ref.query}){separator}{alias}"


def query_schema_sql(
    ref: SourceRef,
    alias: str = "__dqdiff_query",
    as_keyword: bool = True,
) -> str:
    return f"SELECT * FROM {query_table_sql(ref, alias, as_keyword)} WHERE 1=0"


def columns_from_schema(schema: pa.Schema) -> list[ColumnInfo]:
    return [ColumnInfo(field.name, str(field.type), field.nullable) for field in schema]


def columns_from_query(connector: Connector, ref: SourceRef) -> list[ColumnInfo]:
    table = connector.execute_arrow(query_schema_sql(ref)).read_all()
    return columns_from_schema(table.schema)


def projection_sql(columns: Sequence[str], quote) -> str:
    return ", ".join(quote(column) for column in columns) or "*"
