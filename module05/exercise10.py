"""Count numbers divisible by 3 XOR 5: a CPU workload and an arithmetic check."""

import argparse


def count_good(start: int, stop: int) -> int:
    """Count in the half-open interval [start, stop); suitable for pool.map."""
    return sum((number % 3 == 0) != (number % 5 == 0)
               for number in range(start, stop))


def expected_count(n: int) -> int:
    if n < 1:
        raise ValueError("n must be positive")
    # Multiples of 15 were counted twice and must contribute zero.
    return n // 3 + n // 5 - 2 * (n // 15)


def positive_int(value: str) -> int:
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError("n must be positive")
    return n


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n", nargs="?", type=positive_int, default=100_000)
    n = parser.parse_args().n
    count = count_good(1, n + 1)
    print(f"Good numbers: {count}; arithmetic check: {expected_count(n)}")
    print(f"Ratio of good numbers: {count / n:.6f}")


if __name__ == "__main__":
    main()
