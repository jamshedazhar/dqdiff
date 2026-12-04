def test_cleanup_stack_runs_every_action_even_after_failure():
    from e2e_lib.cleanup import CleanupStack

    calls = []
    stack = CleanupStack()
    stack.push("a", lambda: calls.append("a"))
    stack.push("b", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    stack.push("c", lambda: calls.append("c"))

    stats = stack.run()

    assert calls == ["a", "c"]
    assert [stat.status for stat in stats] == ["ok", "failed", "ok"]
