"""Drain a bounded Queue, report task failures, and join non-daemon consumers."""

from queue import Queue
from threading import Thread


def process_items(
    items: list[int], workers: int = 2
) -> tuple[list[tuple[int, int]], list[tuple[int, str]]]:
    if workers < 1:
        raise ValueError("workers must be positive")
    tasks: Queue[int | None] = Queue(maxsize=3)
    results: Queue[tuple[int, int]] = Queue()
    errors: Queue[tuple[int, str]] = Queue()

    def consume() -> None:
        while True:
            item = tasks.get()
            try:
                if item is None:  # One sentinel per consumer.
                    return
                if item < 0:
                    raise ValueError("negative item")
                results.put((item, item * item))
            except ValueError as exc:
                errors.put((item, str(exc)))
            finally:
                tasks.task_done()  # Includes failures AND sentinels.

    threads = [Thread(target=consume, name=f"consumer-{i}")
               for i in range(workers)]
    for thread in threads:
        thread.start()
    for item in items:
        tasks.put(item)  # Backpressure when the queue reaches maxsize.
    for _ in threads:
        tasks.put(None)
    tasks.join()
    for thread in threads:
        thread.join()
    # qsize is stable now: all consumers have exited.
    return ([results.get() for _ in range(results.qsize())],
            [errors.get() for _ in range(errors.qsize())])


def main() -> None:
    results, errors = process_items([1, 2, -1, 3, 4])
    print(f"Results: {sorted(results)}")
    print(f"Failures: {errors}")


if __name__ == "__main__":
    main()
