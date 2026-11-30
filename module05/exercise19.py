"""Compare sequential, thread, and spawn-process execution of one CPU workload."""

import argparse
import multiprocessing
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from time import perf_counter

if __package__:
    from .exercise10 import count_good, expected_count, positive_int
else:
    from exercise10 import count_good, expected_count, positive_int


def partitions(n: int, workers: int) -> list[tuple[int, int]]:
    if n < 1 or workers < 1:
        raise ValueError("n and workers must be positive")
    chunk = (n + workers - 1) // workers
    return [(start, min(start + chunk, n + 1)) for start in range(1, n + 1, chunk)]


def count_chunk(bounds: tuple[int, int]) -> int:
    # Top-level function and plain tuples can be pickled under spawn.
    return count_good(*bounds)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=positive_int, default=500_000)
    parser.add_argument("--workers", type=positive_int, default=2)
    args = parser.parse_args()
    if args.workers > 16:
        parser.error("choose at most 16 workers")
    chunks = partitions(args.n, args.workers)
    print(f"GIL enabled: {sys._is_gil_enabled()}; expected={expected_count(args.n)}")
    start = perf_counter()
    print(f"sequential: {sum(map(count_chunk, chunks))}, {perf_counter() - start:.3f} s")
    for name, executor, options in [
        ("threads", ThreadPoolExecutor, {}),
        ("processes", ProcessPoolExecutor, {"mp_context": multiprocessing.get_context("spawn")}),
    ]:
        start = perf_counter()
        with executor(max_workers=args.workers, **options) as pool:
            total = sum(pool.map(count_chunk, chunks))
        print(f"{name}: {total}, {perf_counter() - start:.3f} s (includes startup)")
    print("Small jobs can be slower in a pool; compare results before timings.")


if __name__ == "__main__":
    main()
