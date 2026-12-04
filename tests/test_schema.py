import pytest

from dqdiff.connectors.base import ColumnInfo
from dqdiff.errors import UnsupportedTypeError
from dqdiff.schema.diff import compare_schemas
from dqdiff.schema.normalize import normalize_columns, normalize_type


def columns(*items):
    return [ColumnInfo(name, type_name) for name, type_name in items]


def test_paimon_bytes_map_to_blob():
    assert normalize_type("BYTES") == "BLOB"


def test_matching_columns_are_identical():
    diff = compare_schemas(
        normalize_columns(columns(("id", "INTEGER"), ("name", "VARCHAR"))),
        normalize_columns(columns(("id", "INTEGER"), ("name", "VARCHAR"))),
    )

    assert [column.status for column in diff.columns] == ["identical", "identical"]
    assert diff.is_compatible({"id", "name"}, {"id"}) is True


def test_type_difference_is_reported():
    diff = compare_schemas(
        normalize_columns(columns(("id", "INTEGER"))),
        normalize_columns(columns(("id", "BIGINT"))),
    )

    assert diff.columns[0].status == "type_differs"
    assert diff.is_compatible({"id"}, {"id"}) is False


def test_one_sided_non_key_column():
    diff = compare_schemas(
        normalize_columns(columns(("id", "INTEGER"), ("legacy", "VARCHAR"))),
        normalize_columns(columns(("id", "INTEGER"))),
    )

    statuses = {column.name: column.status for column in diff.columns}
    assert statuses["legacy"] == "left_only"


def test_excluded_column_is_ignored():
    diff = compare_schemas(
        normalize_columns(columns(("id", "INTEGER"), ("raw", "VARCHAR"))),
        normalize_columns(columns(("id", "INTEGER"))),
        excluded={"raw"},
    )

    assert [column.name for column in diff.columns] == ["id"]
    assert diff.is_compatible({"id"}, {"id"}) is True


def test_column_map_renames_source_columns():
    normalized = normalize_columns(
        columns(("src_id", "INTEGER"), ("name", "VARCHAR")),
        rename={"src_id": "id"},
    )

    assert [column.name for column in normalized] == ["id", "name"]


def test_missing_compared_column_makes_table_incompatible():
    diff = compare_schemas(
        normalize_columns(columns(("id", "INTEGER"))),
        normalize_columns(columns(("id", "INTEGER"))),
    )

    assert diff.is_compatible({"id", "name"}, {"id"}) is False


def test_complex_types_fail_closed():
    with pytest.raises(UnsupportedTypeError):
        normalize_columns(columns(("payload", "STRUCT(a INTEGER)")))
