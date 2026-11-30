"""Observe future exceptions and cancel work that has not started."""

from concurrent.futures import CancelledError, ThreadPoolExecutor
from threading import Event


def main() -> None:
    release = Event()
    started = Event()

    def occupied_worker() -> str:
        started.set()
        release.wait()
        return "finished"

    with ThreadPoolExecutor(max_workers=1) as pool:
        running = pool.submit(occupied_worker)
        try:
            if not started.wait(timeout=5):
                raise TimeoutError("worker did not start")
            queued = pool.submit(int, "42")
            print(f"Cancel running: {running.cancel()}")  # False
            print(f"Cancel queued: {queued.cancel()}")  # True
            try:
                queued.result()
            except CancelledError:
                print("Queued task never ran")
        finally:
            release.set()  # A running thread needs cooperative cancellation.
        print(running.result())
        failed = pool.submit(int, "not-a-number")
        try:
            failed.result()
        except ValueError:
            print("result() re-raised the worker's ValueError")


if __name__ == "__main__":
    main()
