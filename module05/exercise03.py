"""Force a lost update by making every thread read before any thread writes."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier


def lost_updates(workers: int = 4, increments: int = 100) -> int:
    if workers < 2 or increments < 1:
        raise ValueError("use at least two workers and one increment")
    total = 0
    rendezvous = Barrier(workers, timeout=5)

    def increment() -> None:
        nonlocal total
        for _ in range(increments):
            previous = total
            rendezvous.wait()  # All workers read the SAME value.
            total = previous + 1
            rendezvous.wait()  # All writes finish before the next round.

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(increment) for _ in range(workers)]
        for future in futures:
            future.result()  # Surface worker errors, including a broken barrier.
    return total


def main() -> None:
    print(f"Expected: 400; forced lost-update result: {lost_updates()}")
    print("The barriers expose a particular interleaving; they do not fix the race.")


if __name__ == "__main__":
    main()
