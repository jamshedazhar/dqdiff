from dataclasses import dataclass, field

from e2e_lib.config import PairConfig


@dataclass(frozen=True)
class ExpectedResult:
    status: str
    exit_code: int
    different: int | None = None
    left_only: int | None = None
    right_only: int | None = None
    duplicate_keys_min: int | None = None
    min_chunks: int | None = None


@dataclass(frozen=True)
class Case:
    id: str
    dataset: str
    source_table: str
    destination_table: str
    expected: ExpectedResult
    mode: str = "tiered"
    key: tuple[str, ...] | None = None
    where: str | None = None
    chunk_by: str | None = None
    single_chunk: bool = False
    column_map: dict[str, str] = field(default_factory=dict)
    compare: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class RunCase:
    pair: PairConfig
    case: Case


def cases_for(dataset: str, include_volume: bool) -> list[Case]:
    if dataset == "tpch":
        cases = [
            Case(
                "orders_clean",
                "tpch",
                "e2e_tpch_orders",
                "e2e_tpch_orders",
                ExpectedResult("clean", 0),
                key=("o_orderkey",),
            ),
            Case(
                "orders_mismatch",
                "tpch",
                "e2e_tpch_orders",
                "e2e_tpch_orders_bad",
                ExpectedResult("mismatch", 1, different=1, left_only=1, right_only=1),
                key=("o_orderkey",),
            ),
            Case(
                "orders_where",
                "tpch",
                "e2e_tpch_orders",
                "e2e_tpch_orders_bad",
                ExpectedResult("clean", 0),
                key=("o_orderkey",),
                where="o_orderstatus = 'O'",
            ),
        ]
        if include_volume:
            cases.append(
                Case(
                    "lineitem_volume",
                    "tpch",
                    "e2e_tpch_lineitem",
                    "e2e_tpch_lineitem",
                    ExpectedResult("clean", 0, min_chunks=2),
                    key=("l_orderkey", "l_linenumber"),
                )
            )
        return cases
    if dataset == "tpcds":
        return [
            Case(
                "store_sales_clean",
                "tpcds",
                "e2e_tpcds_store_sales",
                "e2e_tpcds_store_sales",
                ExpectedResult("clean", 0),
                key=("ss_ticket_number", "ss_item_sk"),
            ),
            Case(
                "store_sales_where",
                "tpcds",
                "e2e_tpcds_store_sales",
                "e2e_tpcds_store_sales",
                ExpectedResult("clean", 0),
                key=("ss_ticket_number", "ss_item_sk"),
                where="ss_quantity > 0",
            ),
        ]
    if dataset == "tlc":
        cases = [
            Case("trips_clean", "tlc", "e2e_tlc_trips", "e2e_tlc_trips", ExpectedResult("clean", 0), key=("trip_id",)),
            Case(
                "trips_mismatch",
                "tlc",
                "e2e_tlc_trips",
                "e2e_tlc_trips_bad",
                ExpectedResult("mismatch", 1, different=1, left_only=1, right_only=1),
                key=("trip_id",),
            ),
            Case(
                "trips_where",
                "tlc",
                "e2e_tlc_trips",
                "e2e_tlc_trips_bad",
                ExpectedResult("clean", 0),
                key=("trip_id",),
                where="vendorid = 1",
            ),
            Case(
                "trips_keyless",
                "tlc",
                "e2e_tlc_trips",
                "e2e_tlc_trips_bad",
                ExpectedResult("mismatch", 1, different=0, left_only=2, right_only=2),
                mode="keyless",
                single_chunk=True,
            ),
        ]
        if include_volume:
            cases.append(
                Case(
                    "trips_volume",
                    "tlc",
                    "e2e_tlc_trips_volume",
                    "e2e_tlc_trips_volume",
                    ExpectedResult("clean", 0, min_chunks=2),
                    key=("trip_id",),
                )
            )
        return cases
    if dataset == "edge":
        return [
            Case("types_clean", "edge", "e2e_edge_types", "e2e_edge_types", ExpectedResult("clean", 0), key=("id",)),
            Case(
                "types_mismatch",
                "edge",
                "e2e_edge_types",
                "e2e_edge_types_bad",
                ExpectedResult("mismatch", 1, different=1, left_only=1, right_only=1),
                key=("id",),
            ),
            Case(
                "types_composite",
                "edge",
                "e2e_edge_types",
                "e2e_edge_types_bad",
                ExpectedResult("mismatch", 1, different=1, left_only=1, right_only=1),
                key=("id", "part"),
            ),
            Case(
                "types_keyless",
                "edge",
                "e2e_edge_types",
                "e2e_edge_types_bad",
                ExpectedResult("mismatch", 1, different=0, left_only=2, right_only=2),
                mode="keyless",
                single_chunk=True,
            ),
            Case(
                "types_where",
                "edge",
                "e2e_edge_types",
                "e2e_edge_types_bad",
                ExpectedResult("clean", 0),
                key=("id",),
                where="part = '2026-12-01'",
            ),
            Case(
                "types_schema",
                "edge",
                "e2e_edge_types",
                "e2e_edge_types_schema",
                ExpectedResult("incompatible", 2),
                key=("id",),
            ),
            Case(
                "types_duplicate",
                "edge",
                "e2e_edge_types",
                "e2e_edge_types_dup",
                ExpectedResult("mismatch", 1, duplicate_keys_min=1),
                key=("id",),
            ),
            Case(
                "types_column_map",
                "edge",
                "e2e_edge_types",
                "e2e_edge_types_renamed",
                ExpectedResult("clean", 0),
                key=("id",),
                column_map={"name": "full_name"},
            ),
        ]
    raise ValueError(f"unknown dataset: {dataset}")


def expand_cases(datasets: list[str], pairs: list[PairConfig], include_volume: bool) -> list[RunCase]:
    runs: list[RunCase] = []
    for pair in pairs:
        for dataset in datasets:
            for case in cases_for(dataset, include_volume):
                runs.append(RunCase(pair, case))
    return runs


def matches(outcome: dict, expected: ExpectedResult) -> tuple[bool, str | None]:
    status = outcome.get("status")
    if status != expected.status:
        return False, f"status {status!r} != {expected.status!r}"
    for field_name in ("different", "left_only", "right_only"):
        wanted = getattr(expected, field_name)
        if wanted is not None and outcome.get(field_name, 0) != wanted:
            return False, f"{field_name} {outcome.get(field_name, 0)} != {wanted}"
    if expected.duplicate_keys_min is not None:
        actual = outcome.get("duplicate_keys", 0)
        if actual < expected.duplicate_keys_min:
            return False, f"duplicate_keys {actual} < {expected.duplicate_keys_min}"
    if expected.min_chunks is not None:
        actual = outcome.get("chunks", 0)
        if actual < expected.min_chunks:
            return False, f"chunks {actual} < {expected.min_chunks}"
    return True, None
