"""Protect a complete read-modify-write operation with a Lock."""

from concurrent.futures import ThreadPoolExecutor
from threading import Lock


class Counter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = Lock()

    def increment(self) -> None:
        with self._lock:
            self._value += 1

    @property
    def value(self) -> int:
        with self._lock:
            return self._value


def run_counter(workers: int = 4, increments: int = 20_000) -> int:
    if workers < 1 or increments < 0:
        raise ValueError("workers must be positive and increments non-negative")
    counter = Counter()

    def increment_many() -> None:
        for _ in range(increments):
            counter.increment()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(increment_many) for _ in range(workers)]
        for future in futures:
            future.result()
    return counter.value


def main() -> None:
    print(f"Expected: 80000; protected result: {run_counter()}")
    # Do not put exercise03's barriers inside this lock: the other workers
    # could never enter the critical section to reach the barrier.


if __name__ == "__main__":
    main()
