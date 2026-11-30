"""Use an RLock when one protected method calls another protected method."""

from concurrent.futures import ThreadPoolExecutor
from threading import RLock


class Inventory:
    def __init__(self) -> None:
        self._items: dict[str, int] = {}
        self._lock = RLock()

    def add(self, item: str, quantity: int) -> None:
        if quantity < 1:
            raise ValueError("quantity must be positive")
        with self._lock:
            self._items[item] = self._items.get(item, 0) + quantity

    def add_many(self, batch: dict[str, int]) -> None:
        if any(quantity < 1 for quantity in batch.values()):
            raise ValueError("all quantities must be positive")
        with self._lock:
            for item, quantity in batch.items():
                self.add(item, quantity)  # Same thread acquires the RLock again.

    def snapshot(self) -> dict[str, int]:
        with self._lock:
            return self._items.copy()


def main() -> None:
    inventory = Inventory()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(inventory.add_many, [{"apple": 3, "pear": 2}] * 10))
    print(inventory.snapshot())  # {'apple': 30, 'pear': 20}


if __name__ == "__main__":
    main()
