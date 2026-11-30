"""Use native async HTTP and TaskGroup instead of gevent monkey-patching."""

import asyncio
from time import perf_counter

import httpx

if __package__:
    from .common import (PRICE_URL, TIMEOUT, Ticker, parse_ticker, print_tickers,
                         sample_tickers, selected_symbols, ticker_options)
else:
    from common import (PRICE_URL, TIMEOUT, Ticker, parse_ticker, print_tickers,
                        sample_tickers, selected_symbols, ticker_options)


async def get_all_tickers(
    symbols: list[str], *, workers: int = 4, live: bool = False
) -> list[Ticker]:
    if workers < 1:
        raise ValueError("workers must be positive")
    slots = asyncio.Semaphore(workers)
    samples = sample_tickers()
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        async def fetch(symbol: str) -> Ticker:
            async with slots:
                if not live:
                    await asyncio.sleep(0.05)
                    return Ticker(symbol=symbol, price=samples[symbol])
                response = await client.get(PRICE_URL, params={"symbol": symbol})
                response.raise_for_status()
                return parse_ticker(response.json(), symbol)

        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(fetch(symbol)) for symbol in symbols]
        # All tasks completed successfully; a failure cancels sibling tasks.
        return [task.result() for task in tasks]


def main() -> None:
    args = ticker_options(__doc__)
    start = perf_counter()
    try:
        tickers = asyncio.run(get_all_tickers(
            selected_symbols(args.limit), workers=args.workers, live=args.live))
    except* (httpx.HTTPError, ValueError) as errors:
        for error in errors.exceptions:
            print(f"Ticker request failed: {error}")
        raise SystemExit(1)
    else:
        print_tickers(tickers, perf_counter() - start, live=args.live)


if __name__ == "__main__":
    main()
