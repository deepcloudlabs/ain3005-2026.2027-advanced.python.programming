"""Limit access to a scarce resource independently of the thread-pool size."""

from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore, Lock
from time import sleep


def download_batch(items: int = 8, capacity: int = 3) -> tuple[list[int], int]:
    if items < 0 or capacity < 1:
        raise ValueError("items must be non-negative and capacity positive")
    slots = BoundedSemaphore(capacity)
    counter_lock = Lock()
    active = peak = 0

    def download(item: int) -> int:
        nonlocal active, peak
        with slots:  # Always returns the permit, even if the body raises.
            with counter_lock:
                active += 1
                peak = max(peak, active)
            try:
                sleep(0.03)
                return item * 100
            finally:
                with counter_lock:
                    active -= 1

    with ThreadPoolExecutor(max_workers=8) as pool:
        sizes = list(pool.map(download, range(items)))
    return sizes, peak


def main() -> None:
    sizes, peak = download_batch()
    print(f"Sizes in input order: {sizes}")
    print(f"Peak simultaneous downloads: {peak} (at most 3)")


if __name__ == "__main__":
    main()
