"""Subclass Thread and stop it cooperatively with an Event."""

from threading import Event, Thread


class Monitor(Thread):
    def __init__(self, interval: float = 0.05) -> None:
        if interval <= 0:
            raise ValueError("interval must be positive")
        super().__init__(name="monitor", daemon=False)
        self.interval = interval
        self.stop_requested = Event()  # Do not shadow Thread._stop().
        self.started = Event()
        self.checks = 0

    def run(self) -> None:
        self.started.set()
        while not self.stop_requested.wait(self.interval):
            self.checks += 1  # Only this thread writes; main reads after join.


def main() -> None:
    monitor = Monitor()
    monitor.start()
    try:
        monitor.started.wait()
        monitor.stop_requested.wait(0.18)
    finally:
        monitor.stop_requested.set()  # Wakes the wait promptly.
        monitor.join()
    print(f"{monitor.name}: {monitor.checks} checks; alive={monitor.is_alive()}")
    print("A daemon could be abandoned at exit; this worker is stopped and joined.")


if __name__ == "__main__":
    main()
