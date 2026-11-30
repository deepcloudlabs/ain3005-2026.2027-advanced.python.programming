"""Collect thread-pool futures as they finish and report per-symbol failures."""

from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from time import perf_counter

import httpx

if __package__:
    from .common import Ticker, get_ticker, print_tickers, selected_symbols, ticker_options
else:
    from common import Ticker, get_ticker, print_tickers, selected_symbols, ticker_options


def get_all_tickers(
    symbols: list[str], *, workers: int = 4, live: bool = False
) -> tuple[list[Ticker], dict[str, str]]:
    tickers: list[Ticker] = []
    errors: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures: dict[Future[Ticker], str] = {
            pool.submit(get_ticker, symbol, live=live): symbol for symbol in symbols
        }
        for future in as_completed(futures):
            symbol = futures[future]
            try:
                tickers.append(future.result())
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                errors[symbol] = str(exc)
    return tickers, errors


def main() -> None:
    args = ticker_options(__doc__)
    start = perf_counter()
    tickers, errors = get_all_tickers(
        selected_symbols(args.limit), workers=args.workers, live=args.live)
    print_tickers(tickers, perf_counter() - start, live=args.live)
    for symbol, message in errors.items():
        print(f"{symbol} failed: {message}")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
