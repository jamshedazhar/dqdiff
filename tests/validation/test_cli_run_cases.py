import contextlib
import threading


def test_run_cases_uses_workers_and_preserves_order():
    from e2e_lib.cli import _run_cases

    barrier = threading.Barrier(3, timeout=5)

    class FakeRunner:
        def __init__(self):
            self.active = 0
            self.max_active = 0
            self.lock = threading.Lock()

        def run(self, value):
            with self.lock:
                self.active += 1
                self.max_active = max(self.max_active, self.active)
            if value < 3:
                with contextlib.suppress(threading.BrokenBarrierError):
                    barrier.wait()
            with self.lock:
                self.active -= 1
            return value * 2

    runner = FakeRunner()
    seen = []
    started = []
    results = _run_cases(
        runner,
        list(range(6)),
        workers=3,
        on_start=lambda index, run: started.append((index, run)),
        on_result=lambda index, result: seen.append((index, result)),
    )

    assert results == [0, 2, 4, 6, 8, 10]
    assert runner.max_active == 3
    assert sorted(started) == [(index, index) for index in range(6)]
    assert sorted(seen) == [(index, index * 2) for index in range(6)]


def test_run_cases_single_worker_is_sequential():
    from e2e_lib.cli import _run_cases

    class FakeRunner:
        def __init__(self):
            self.active = 0
            self.max_active = 0

        def run(self, value):
            self.active += 1
            self.max_active = max(self.max_active, self.active)
            self.active -= 1
            return value * 2

    runner = FakeRunner()

    assert _run_cases(runner, [1, 2, 3], workers=1) == [2, 4, 6]
    assert runner.max_active == 1
