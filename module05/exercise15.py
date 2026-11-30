"""Build a bounded buffer with Condition predicates and an explicit close."""

from collections import deque
from concurrent.futures import ThreadPoolExecutor
from threading import Condition


class BoundedBuffer[T]:
    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._items: deque[T] = deque()
        self._changed = Condition()
        self._closed = False

    def put(self, item: T) -> None:
        with self._changed:
            self._changed.wait_for(
                lambda: self._closed or len(self._items) < self._capacity)
            if self._closed:
                raise ValueError("buffer is closed")
            self._items.append(item)
            self._changed.notify_all()

    def get(self) -> T:
        with self._changed:
            self._changed.wait_for(lambda: self._closed or bool(self._items))
            if not self._items:
                raise EOFError("closed buffer is empty")
            item = self._items.popleft()
            self._changed.notify_all()
            return item

    def close(self) -> None:
        with self._changed:
            self._closed = True
            self._changed.notify_all()  # Wake both producers and consumers.


def main() -> None:
    buffer = BoundedBuffer[int](2)

    def produce(start: int) -> None:
        for number in range(start, start + 5):
            buffer.put(number)

    def consume() -> list[int]:
        result = []
        while True:
            try:
                result.append(buffer.get())
            except EOFError:
                return result

    with ThreadPoolExecutor(max_workers=4) as pool:
        consumers = [pool.submit(consume) for _ in range(2)]
        producers = [pool.submit(produce, start) for start in (0, 5)]
        try:
            for future in producers:
                future.result()
        finally:
            buffer.close()
        consumed = [item for future in consumers for item in future.result()]
    print(sorted(consumed))  # Every number 0..9 exactly once.


if __name__ == "__main__":
    main()
