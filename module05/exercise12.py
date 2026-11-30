"""Make check-and-act atomic and prevent transfer deadlocks with lock ordering."""

from concurrent.futures import ThreadPoolExecutor
from threading import Lock


class Account:
    """Balances and amounts are integer minor units (for example, cents)."""

    def __init__(self, number: str, balance: int) -> None:
        if type(balance) is not int or balance < 0:
            raise ValueError("balance must be a non-negative integer")
        self.number = number
        self._balance = balance
        self._lock = Lock()

    @property
    def balance(self) -> int:
        with self._lock:
            return self._balance

    def withdraw(self, amount: int) -> None:
        if type(amount) is not int or amount <= 0:
            raise ValueError("amount must be a positive integer")
        with self._lock:
            if self._balance < amount:
                raise ValueError("insufficient balance")
            self._balance -= amount


def transfer(source: Account, target: Account, amount: int) -> None:
    if source is target:
        raise ValueError("source and target must differ")
    if type(amount) is not int or amount <= 0:
        raise ValueError("amount must be a positive integer")
    # Object identity gives a unique, stable order for these in-memory objects,
    # even if two different accounts accidentally have the same account number.
    first, second = sorted((source, target), key=id)
    with first._lock, second._lock:
        if source._balance < amount:
            raise ValueError("insufficient balance")
        source._balance -= amount
        target._balance += amount


def main() -> None:
    alice, bob = Account("A", 1_000), Account("B", 1_000)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(transfer, alice, bob, 100),
                   pool.submit(transfer, bob, alice, 50)]
        for future in futures:
            future.result()
    print(f"A={alice.balance}, B={bob.balance}, total={alice.balance + bob.balance}")


if __name__ == "__main__":
    main()
