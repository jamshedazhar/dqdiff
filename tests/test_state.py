from dqdiff.state.store import StateStore


def new_store(tmp_path):
    store = StateStore(tmp_path / "state.duckdb")
    store.create_run("r1", "config-hash", "md5", 1)
    store.upsert_table("r1", "sales.orders", "tiered")
    return store


def test_resume_skips_finished_chunks(tmp_path):
    store = new_store(tmp_path)
    store.set_chunk_status("r1", "sales.orders", "c1", "clean")
    store.set_chunk_status("r1", "sales.orders", "c2", "pending")

    assert store.pending_chunks("r1", "sales.orders") == ["c2"]


def test_fresh_run_clears_previous_chunks(tmp_path):
    store = new_store(tmp_path)
    store.set_chunk_status("r1", "sales.orders", "c1", "mismatch")

    store.create_run("r1", "new-hash", "md5", 1)

    assert store.pending_chunks("r1", "sales.orders") == []
    assert store.run_info("r1")[0] == "new-hash"


def test_reopen_preserves_state(tmp_path):
    path = tmp_path / "state.duckdb"
    store = StateStore(path)
    store.create_run("r1", "config-hash", "md5", 1)
    store.upsert_table("r1", "sales.orders", "tiered")
    store.set_chunk_status("r1", "sales.orders", "c1", "done")
    store.close()

    reopened = StateStore(path)

    assert reopened.pending_chunks("r1", "sales.orders") == []
    reopened.close()


def test_summary_counts(tmp_path):
    store = new_store(tmp_path)
    store.set_chunk_status(
        "r1",
        "sales.orders",
        "c1",
        "done",
        counts={
            "left_count": 10,
            "right_count": 10,
            "different": 2,
            "left_only": 1,
            "right_only": 3,
        },
    )
    store.set_table_status("r1", "sales.orders", "done")
    store.finish_run("r1", "mismatch")

    summary = store.summary("r1")

    assert summary.tables == 1
    assert summary.different == 2
    assert summary.left_only == 1
    assert summary.right_only == 3
    assert summary.status == "mismatch"


def test_reset_in_progress_returns_chunks_to_pending(tmp_path):
    store = new_store(tmp_path)
    store.set_chunk_status("r1", "sales.orders", "c1", "keyhash")
    store.set_chunk_status("r1", "sales.orders", "c2", "planned")

    store.reset_in_progress("r1")

    assert store.pending_chunks("r1", "sales.orders") == ["c1", "c2"]


def test_state_has_no_row_or_key_columns(tmp_path):
    store = new_store(tmp_path)
    columns = store.column_names()

    assert "predicate" not in columns
    assert "row_hash" not in columns
    assert "__key" not in columns
    assert "row_value" not in columns


def test_accepts_budget_and_skipped_status(tmp_path):
    store = new_store(tmp_path)
    store.set_chunk_status("r1", "sales.orders", "c1", "error_budget")
    store.set_chunk_status("r1", "sales.orders", "c2", "skipped")

    assert store.pending_chunks("r1", "sales.orders") == []
