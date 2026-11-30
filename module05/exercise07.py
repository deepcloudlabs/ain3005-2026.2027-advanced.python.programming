"""Keep asyncio responsive by offloading a blocking HTTP function to threads."""

import asyncio
from time import perf_counter

import httpx

if __package__:
    from .common import Ticker, get_ticker, print_tickers, selected_symbols, ticker_options
else:
    from common import Ticker, get_ticker, print_tickers, selected_symbols, ticker_options


async def get_all_tickers(
    symbols: list[str], *, workers: int = 4, live: bool = False
) -> list[Ticker]:
    if workers < 1:
        raise ValueError("workers must be positive")
    slots = asyncio.Semaphore(workers)

    async def fetch(symbol: str) -> Ticker:
        async with slots:
            # async def alone does not make a blocking library asynchronous.
            return await asyncio.to_thread(get_ticker, symbol, live=live)

    return await asyncio.gather(*(fetch(symbol) for symbol in symbols))


def main() -> None:
    args = ticker_options(__doc__)
    start = perf_counter()
    try:
        tickers = asyncio.run(get_all_tickers(
            selected_symbols(args.limit), workers=args.workers, live=args.live))
    except (httpx.HTTPError, ValueError) as exc:
        raise SystemExit(f"Ticker request failed: {exc}") from exc
    print_tickers(tickers, perf_counter() - start, live=args.live)


if __name__ == "__main__":
    main()
