"""Use a reusable Barrier so no worker starts the next phase too early."""

from concurrent.futures import ThreadPoolExecutor
from queue import SimpleQueue
from threading import Barrier
from time import sleep


def phased_work(workers: int = 3) -> list[tuple[str, int]]:
    if workers < 1:
        raise ValueError("workers must be positive")
    barrier = Barrier(workers, timeout=5)
    events: SimpleQueue[tuple[str, int]] = SimpleQueue()

    def work(number: int) -> None:
        sleep(number * 0.01)
        events.put(("loaded", number))
        barrier.wait()
        events.put(("processed", number))
        barrier.wait()
        events.put(("saved", number))

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(work, range(workers)))
    return [events.get() for _ in range(workers * 3)]


def main() -> None:
    for phase, worker in phased_work():
        print(f"worker-{worker}: {phase}")


if __name__ == "__main__":
    main()
