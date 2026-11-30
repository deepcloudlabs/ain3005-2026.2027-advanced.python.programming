"""Observe an unprotected increment; one correct run does not prove thread safety."""

import sys
from threading import Thread


def run_counter(workers: int = 4, increments: int = 20_000) -> int:
    if workers < 1 or increments < 0:
        raise ValueError("workers must be positive and increments non-negative")
    total = 0

    def increment() -> None:
        nonlocal total
        for _ in range(increments):
            total += 1  # A compound operation, not a synchronization contract.

    threads = [Thread(target=increment) for _ in range(workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return total


def main() -> None:
    print(f"GIL enabled: {sys._is_gil_enabled()}")
    print(f"Expected: 80000; observed: {run_counter()}")
    print("This may print the expected value. Exercise 03 forces a lost update.")


if __name__ == "__main__":
    main()
