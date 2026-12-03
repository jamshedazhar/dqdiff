from pathlib import Path
from textwrap import dedent

import pytest

from dqdiff.config.loader import load_mapping
from dqdiff.errors import MappingValidationError

BASE = """
connections:
  glue: {type: glue_iceberg}
  mc: {type: maxcompute}
runtime:
  temp_dir: .tmp
tables:
  - name: sales.orders
    source: {connection: glue, database: sales, table: orders, where: "dt = '2026-12-01'"}
    destination: {connection: mc, database: sales, table: orders, where: "dt = '2026-12-01'"}
    key: order_id
"""


def write_mapping(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "mapping.yaml"
    path.write_text(dedent(text), encoding="utf-8")
    return path


def test_loads_valid_mapping(tmp_path):
    config = load_mapping(write_mapping(tmp_path, BASE))

    assert config.tables[0].source.table == "orders"
    assert config.tables[0].key == ["order_id"]
    assert config.tables[0].compare.require_matching_columns is True
    assert config.runtime.duckdb_memory_limit == "40%"
    assert config.runtime.rss_guard_percent == 70


def test_accepts_query_source(tmp_path):
    text = BASE.replace(
        "source: {connection: glue, database: sales, table: orders, where: \"dt = '2026-12-01'\"}",
        "source: {connection: glue, query: 'SELECT order_id, dt FROM sales.orders'}",
    )

    config = load_mapping(write_mapping(tmp_path, text))

    assert config.tables[0].source.query is not None
    assert config.tables[0].source.table is None


def test_rejects_table_and_query_together(tmp_path):
    text = BASE.replace(
        "table: orders, where: \"dt = '2026-12-01'\"",
        "table: orders, query: 'SELECT 1', where: \"dt = '2026-12-01'\"",
        1,
    )

    with pytest.raises(MappingValidationError, match="exactly one"):
        load_mapping(write_mapping(tmp_path, text))


def test_rejects_missing_connection_reference(tmp_path):
    text = BASE.replace("connection: mc", "connection: missing")

    with pytest.raises(MappingValidationError, match="unknown connection"):
        load_mapping(write_mapping(tmp_path, text))


def test_rejects_excluded_key(tmp_path):
    text = BASE + "    exclude_columns: [order_id]\n"

    with pytest.raises(MappingValidationError, match="key"):
        load_mapping(write_mapping(tmp_path, text))


def test_omitted_key_selects_keyless_mode(tmp_path):
    text = BASE.replace("    key: order_id\n", "")

    config = load_mapping(write_mapping(tmp_path, text))

    assert config.tables[0].key is None
    assert config.tables[0].effective_mode == "keyless"


def test_table_defaults_fill_source_mode_and_compare(tmp_path):
    text = """
    connections:
      glue: {type: glue_hive}
      mc: {type: maxcompute}
    defaults:
      source: glue
      mode: schema_only
      compare: {require_matching_columns: false}
    tables:
      - name: orders
        destination: {connection: mc, database: sales, table: orders}
    """

    config = load_mapping(write_mapping(tmp_path, text))

    table = config.tables[0]
    assert table.source.connection == "glue"
    assert table.source.database == "sales"
    assert table.source.table == "orders"
    assert table.mode == "schema_only"
    assert table.compare.require_matching_columns is False


def test_default_source_rejects_query_destination(tmp_path):
    text = """
    connections:
      glue: {type: glue_hive}
      mc: {type: maxcompute}
    defaults:
      source: glue
    tables:
      - name: orders
        destination: {connection: mc, query: "SELECT * FROM orders"}
    """

    with pytest.raises(MappingValidationError, match="explicit source"):
        load_mapping(write_mapping(tmp_path, text))


def test_rejects_memory_limit_above_half_of_ram(tmp_path):
    text = BASE.replace("temp_dir: .tmp", "temp_dir: .tmp\n  duckdb_memory_limit: 60%")

    with pytest.raises(MappingValidationError, match="between 1 and 50"):
        load_mapping(write_mapping(tmp_path, text))


def test_rejects_unknown_hash_function(tmp_path):
    text = BASE.replace("  temp_dir: .tmp", "  temp_dir: .tmp\n  hash_function: crc32")

    with pytest.raises(MappingValidationError):
        load_mapping(write_mapping(tmp_path, text))


def test_rejects_exact_mode_without_key(tmp_path):
    text = BASE.replace("    key: order_id\n", "    mode: exact\n")

    with pytest.raises(MappingValidationError, match="exact mode"):
        load_mapping(write_mapping(tmp_path, text))


def test_rejects_keyless_mode_with_key(tmp_path):
    text = BASE.replace("    key: order_id\n", "    key: order_id\n    mode: keyless\n")

    with pytest.raises(MappingValidationError, match="keyless mode"):
        load_mapping(write_mapping(tmp_path, text))


def test_rejects_duplicate_table_names(tmp_path):
    text = BASE + BASE.split("tables:\n")[1].replace("sales.orders", "sales.orders")

    with pytest.raises(MappingValidationError, match="duplicate table"):
        load_mapping(write_mapping(tmp_path, text))


def test_accepts_dlf_paimon_alias(tmp_path):
    text = BASE.replace("type: maxcompute", "type: dlf_paimon")

    config = load_mapping(write_mapping(tmp_path, text))

    assert config.connections["mc"].type == "dlf_paimon"


def test_rejects_unknown_connector_type(tmp_path):
    text = BASE.replace("type: maxcompute", "type: unknown_db")

    with pytest.raises(MappingValidationError, match="unknown connector type"):
        load_mapping(write_mapping(tmp_path, text))
