"""Measure sequential blocking I/O as a baseline for exercises 07-09."""

from time import perf_counter

import httpx

if __package__:
    from .common import get_ticker, print_tickers, selected_symbols, ticker_options
else:
    from common import get_ticker, print_tickers, selected_symbols, ticker_options


def main() -> None:
    args = ticker_options(__doc__)
    start = perf_counter()
    try:
        tickers = [get_ticker(symbol, live=args.live)
                   for symbol in selected_symbols(args.limit)]
    except (httpx.HTTPError, ValueError) as exc:
        raise SystemExit(f"Ticker request failed: {exc}") from exc
    print_tickers(tickers, perf_counter() - start, live=args.live)


if __name__ == "__main__":
    main()
