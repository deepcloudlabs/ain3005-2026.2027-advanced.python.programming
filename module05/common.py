"""Shared ticker data and CLI options; all network access is explicitly opt-in."""

import argparse
import json
from pathlib import Path
from time import sleep
from typing import TypedDict

import httpx

RESOURCE_DIR = Path(__file__).resolve().parent / "resources"
OUTPUT_DIR = Path(__file__).resolve().parent / "output"
PRICE_URL = "https://api.binance.com/api/v3/ticker/price"
TIMEOUT = 5.0


class Ticker(TypedDict):
    symbol: str
    price: str


def sample_tickers() -> dict[str, str]:
    """Fictional prices for reproducible exercises, not market data."""
    return json.loads((RESOURCE_DIR / "tickers.json").read_text(encoding="utf-8"))


def parse_ticker(data: object, symbol: str) -> Ticker:
    if not isinstance(data, dict) or data.get("symbol") != symbol:
        raise ValueError(f"Unexpected ticker response for {symbol}")
    price = data.get("price")
    if not isinstance(price, str):
        raise ValueError(f"Missing price for {symbol}")
    return Ticker(symbol=symbol, price=price)


def get_ticker(symbol: str, *, live: bool = False) -> Ticker:
    if not live:
        sleep(0.05)  # Simulate waiting for a server.
        return Ticker(symbol=symbol, price=sample_tickers()[symbol])
    # Each call owns its client; no shared mutable session across workers.
    with httpx.Client(timeout=TIMEOUT) as client:
        response = client.get(PRICE_URL, params={"symbol": symbol})
        response.raise_for_status()
        return parse_ticker(response.json(), symbol)


def bounded_int(minimum: int, maximum: int):
    def parse(value: str) -> int:
        number = int(value)
        if not minimum <= number <= maximum:
            raise argparse.ArgumentTypeError(f"choose {minimum}..{maximum}")
        return number
    return parse


def ticker_options(description: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--live", action="store_true", help="call the public Binance API")
    parser.add_argument("--limit", type=bounded_int(1, 6), default=6)
    parser.add_argument("--workers", type=bounded_int(1, 16), default=4)
    return parser.parse_args()


def selected_symbols(limit: int) -> list[str]:
    return list(sample_tickers())[:limit]


def print_tickers(tickers: list[Ticker], elapsed: float, *, live: bool) -> None:
    print("LIVE prices" if live else "OFFLINE: fictional sample prices")
    for ticker in tickers:
        print(f"{ticker['symbol']}: {ticker['price']}")
    print(f"Elapsed: {elapsed:.3f} s (timings vary)")
