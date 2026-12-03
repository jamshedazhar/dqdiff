import pytest

from dqdiff.config.models import CompareOptions, SourceRef, TableMapping
from dqdiff.connectors.base import ColumnInfo
from dqdiff.engine.plan import ComparisonPlan
from dqdiff.errors import MappingValidationError
from dqdiff.schema.normalize import normalize_columns


def table(key=("id",), **options):
    return TableMapping(
        name="t",
        source=SourceRef(connection="src", table="t"),
        destination=SourceRef(connection="dst", table="t"),
        key=list(key) if key else None,
        **options,
    )


def columns(*names):
    return normalize_columns([ColumnInfo(name, "VARCHAR") for name in names])


def test_plan_uses_one_canonical_column_order_for_both_sides():
    plan = ComparisonPlan.build(
        table(),
        columns("id", "name", "note"),
        columns("note", "id", "name"),
    )

    assert [column.name for column in plan.source_active] == ["id", "name", "note"]
    assert [column.name for column in plan.destination_active] == ["id", "name", "note"]
    assert [column.name for column in plan.columns] == ["id", "name", "note"]


def test_plan_excludes_key_ignored_and_excluded_columns():
    plan = ComparisonPlan.build(
        table(exclude_columns=["ingest_ts"], compare=CompareOptions(ignore=["scratch"])),
        columns("id", "name", "scratch", "ingest_ts"),
        columns("id", "name", "scratch", "ingest_ts"),
    )

    assert plan.key == ("id",)
    assert plan.compared == frozenset({"name"})
    assert [column.name for column in plan.source_active] == ["id", "name"]


def test_plan_compare_columns_subset_is_respected():
    plan = ComparisonPlan.build(
        table(compare=CompareOptions(columns=["note"])),
        columns("id", "name", "note"),
        columns("id", "name", "note"),
    )

    assert plan.compared == frozenset({"note"})
    assert [column.name for column in plan.source_active] == ["id", "note"]


def test_plan_drill_columns_include_context():
    plan = ComparisonPlan.build(
        table(compare=CompareOptions(context=["note"])),
        columns("id", "name", "note"),
        columns("note", "id", "name"),
    )

    assert [column.name for column in plan.source_drill] == ["id", "name", "note"]
    assert [column.name for column in plan.destination_drill] == ["id", "name", "note"]


def test_duplicate_logical_columns_fail_closed():
    source_columns = normalize_columns(
        [ColumnInfo("id", "VARCHAR"), ColumnInfo("a", "VARCHAR"), ColumnInfo("a", "VARCHAR")]
    )
    with pytest.raises(MappingValidationError, match="duplicate logical"):
        ComparisonPlan.build(table(), source_columns, source_columns)


def test_allow_missing_compares_common_columns():
    plan = ComparisonPlan.build(
        table(compare=CompareOptions(allow_schema_mismatch=True)),
        columns("id", "name"),
        normalize_columns([ColumnInfo("id", "VARCHAR")]),
        allow_missing=True,
    )

    assert plan.compared == frozenset()
    assert [column.name for column in plan.columns] == ["id"]
