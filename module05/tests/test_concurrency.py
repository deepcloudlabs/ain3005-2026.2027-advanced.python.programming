"""Check invariants and forced interleavings, never machine-specific speedups."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event

import pytest

from module05 import exercise03, exercise04, exercise07, exercise08, exercise09
from module05.common import sample_tickers
from module05.exercise10 import count_good, expected_count
from module05.exercise11 import Inventory
from module05.exercise12 import Account, transfer
from module05.exercise13 import download_batch
from module05.exercise14 import Monitor
from module05.exercise15 import BoundedBuffer
from module05.exercise16 import phased_work
from module05.exercise17 import process_items
from module05.exercise19 import count_chunk, partitions
from module05.exercise20 import check_links, fail_fast_demo


def test_forced_interleaving_loses_updates():
    assert exercise03.lost_updates(workers=4, increments=25) == 25


def test_lock_preserves_every_increment_across_repeated_runs():
    for _ in range(2):
        assert exercise04.run_counter(workers=6, increments=1_000) == 6_000


def test_check_and_withdraw_is_atomic():
    account = Account("A", 100)
    barrier = Barrier(2, timeout=5)

    def withdraw():
        barrier.wait()
        try:
            account.withdraw(80)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: withdraw(), range(2)))
    assert sorted(outcomes) == [False, True]
    assert account.balance == 20


def test_opposite_transfers_conserve_balance():
    first, second = Account("A", 1_000), Account("B", 1_000)
    barrier = Barrier(2, timeout=5)

    def repeat(source, target):
        barrier.wait()
        for _ in range(100):
            transfer(source, target, 1)

    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [pool.submit(repeat, first, second), pool.submit(repeat, second, first)]
        for task in tasks:
            task.result(timeout=5)
    assert first.balance == second.balance == 1_000
    with pytest.raises(ValueError):
        transfer(first, first, 1)
    with pytest.raises(ValueError):
        transfer(first, second, 1_001)
    assert first.balance == second.balance == 1_000


def test_rlock_nested_calls_and_snapshot():
    inventory = Inventory()
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(inventory.add_many, [{"apple": 2}] * 20))
    snapshot = inventory.snapshot()
    snapshot["apple"] = -1
    assert inventory.snapshot() == {"apple": 40}


def test_semaphore_bounds_resource_use():
    results, peak = download_batch(items=10, capacity=2)
    assert results == [i * 100 for i in range(10)]
    assert 1 <= peak <= 2


def test_event_wakes_monitor_without_waiting_for_interval():
    monitor = Monitor(interval=60)
    monitor.start()
    try:
        assert monitor.started.wait(timeout=2)
    finally:
        monitor.stop_requested.set()
        monitor.join(timeout=2)
    assert not monitor.is_alive()


def test_buffer_close_drains_then_signals_eof():
    buffer = BoundedBuffer[int](1)
    buffer.put(42)
    buffer.close()
    assert buffer.get() == 42
    with pytest.raises(EOFError):
        buffer.get()
    with pytest.raises(ValueError, match="closed"):
        buffer.put(1)


@pytest.mark.parametrize("full", [False, True])
def test_buffer_close_wakes_a_waiting_worker(full):
    buffer = BoundedBuffer[int](1)
    if full:
        buffer.put(1)
    started = Event()

    def blocked_operation():
        started.set()
        if full:
            buffer.put(2)
        else:
            buffer.get()

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(blocked_operation)
        try:
            assert started.wait(2)
        finally:
            buffer.close()
        with pytest.raises(ValueError if full else EOFError):
            future.result(timeout=2)


def test_barrier_separates_all_three_phases():
    events = phased_work(4)
    assert [phase for phase, _ in events] == (
        ["loaded"] * 4 + ["processed"] * 4 + ["saved"] * 4)
    assert sorted(worker for _, worker in events[:4]) == list(range(4))


@pytest.mark.parametrize("items", [[], [1, 1, 2], [-1, 3, -2]])
def test_queue_processes_each_item_once_and_drains_failures(items):
    results, errors = process_items(items, workers=3)
    assert sorted(results) == sorted((i, i * i) for i in items if i >= 0)
    assert sorted(i for i, _ in errors) == sorted(i for i in items if i < 0)


@pytest.mark.parametrize("n", [1, 3, 5, 15, 16, 101])
def test_cpu_partitioning_has_no_gaps_or_overlap(n):
    chunks = partitions(n, 4)
    assert [i for a, b in chunks for i in range(a, b)] == list(range(1, n + 1))
    assert sum(map(count_chunk, chunks)) == count_good(1, n + 1) == expected_count(n)


def test_to_thread_really_overlaps_blocking_calls(monkeypatch):
    rendezvous = Barrier(3, timeout=5)

    def blocking_fetch(symbol, *, live):
        rendezvous.wait()  # Would break if the calls ran sequentially.
        return {"symbol": symbol, "price": "1"}

    monkeypatch.setattr(exercise07, "get_ticker", blocking_fetch)
    rows = asyncio.run(exercise07.get_all_tickers(["A", "B", "C"], workers=3))
    assert [row["symbol"] for row in rows] == ["A", "B", "C"]


def test_native_async_results_match_the_offline_dataset():
    symbols = list(sample_tickers())
    rows = asyncio.run(exercise08.get_all_tickers(symbols, workers=2))
    assert {row["symbol"]: row["price"] for row in rows} == sample_tickers()


def test_thread_pool_reports_one_failure_without_losing_successes(monkeypatch):
    def fetch(symbol, *, live):
        if symbol == "bad":
            raise ValueError("bad response")
        return {"symbol": symbol, "price": "1"}

    monkeypatch.setattr(exercise09, "get_ticker", fetch)
    rows, errors = exercise09.get_all_tickers(["good", "bad"])
    assert rows == [{"symbol": "good", "price": "1"}]
    assert errors == {"bad": "bad response"}


def test_async_timeout_and_known_failure_are_results():
    results = asyncio.run(check_links(
        [("ok", 0), ("slow", 1), ("broken", 0)], workers=1, timeout=0.01))
    assert results == {"ok": "200 OK", "slow": "timeout", "broken": "simulated missing page"}


def test_taskgroup_cancels_siblings_and_runs_cleanup():
    assert asyncio.run(fail_fast_demo())
