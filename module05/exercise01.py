"""Start and join a named thread; read its result only after it finishes."""

from queue import SimpleQueue
from threading import Thread, current_thread


def count(n: int, results: SimpleQueue[int]) -> None:
    total = 0
    for _ in range(n):
        total += 1
    print(f"{current_thread().name}: finished counting")
    results.put(total)


def main() -> None:
    results: SimpleQueue[int] = SimpleQueue()
    worker = Thread(target=count, args=(100_000, results), name="counter")
    print(f"Before start: alive={worker.is_alive()}")
    worker.start()  # target=count passes the function; count(...) would call it here.
    worker.join()  # Start all workers before joining when there is more than one.
    print(f"After join: alive={worker.is_alive()}, result={results.get()}")
    # A Thread may be started only once; create a new one to repeat the work.


if __name__ == "__main__":
    main()
