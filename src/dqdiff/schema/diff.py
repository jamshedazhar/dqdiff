from dataclasses import dataclass
from typing import Literal

from dqdiff.schema.normalize import LogicalColumn

ColumnStatus = Literal["identical", "type_differs", "left_only", "right_only"]


@dataclass(frozen=True)
class ColumnDiff:
    name: str
    left_type: str | None
    right_type: str | None
    status: ColumnStatus


@dataclass(frozen=True)
class SchemaDiff:
    columns: list[ColumnDiff]

    def by_name(self) -> dict[str, ColumnDiff]:
        return {column.name: column for column in self.columns}

    def is_compatible(self, compared_columns: set[str], key: set[str]) -> bool:
        by_name = self.by_name()
        for name in compared_columns | key:
            column = by_name.get(name)
            if column is None or column.status != "identical":
                return False
        return True


def compare_schemas(
    left: list[LogicalColumn],
    right: list[LogicalColumn],
    excluded: set[str] | None = None,
) -> SchemaDiff:
    excluded = excluded or set()
    left_by_name = {column.name: column for column in left if column.name not in excluded}
    right_by_name = {column.name: column for column in right if column.name not in excluded}
    ordered_names = list(left_by_name) + [
        name for name in right_by_name if name not in left_by_name
    ]

    columns = []
    for name in ordered_names:
        left_column = left_by_name.get(name)
        right_column = right_by_name.get(name)
        if left_column is None:
            status: ColumnStatus = "right_only"
        elif right_column is None:
            status = "left_only"
        elif left_column.type_name == right_column.type_name:
            status = "identical"
        else:
            status = "type_differs"
        columns.append(
            ColumnDiff(
                name=name,
                left_type=left_column.type_name if left_column else None,
                right_type=right_column.type_name if right_column else None,
                status=status,
            )
        )
    return SchemaDiff(columns)
