"""Save sample symbols, or explicitly refresh the symbol list over HTTP."""

import argparse
import json
from pathlib import Path

import httpx

if __package__:
    from .common import OUTPUT_DIR, PRICE_URL, TIMEOUT, sample_tickers
else:
    from common import OUTPUT_DIR, PRICE_URL, TIMEOUT, sample_tickers


def get_symbols(*, live: bool = False) -> list[str]:
    if not live:
        return list(sample_tickers())
    with httpx.Client(timeout=TIMEOUT) as client:
        response = client.get(PRICE_URL)
        response.raise_for_status()
        tickers = response.json()
    if not isinstance(tickers, list) or not all(
        isinstance(row, dict) and isinstance(row.get("symbol"), str)
        for row in tickers
    ):
        raise ValueError("Expected a list of ticker objects")
    return sorted({row["symbol"] for row in tickers})


def save_symbols(symbols: list[str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(symbols, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR / "symbols.json")
    args = parser.parse_args()
    try:
        symbols = get_symbols(live=args.live)
        save_symbols(symbols, args.output)
    except (httpx.HTTPError, ValueError, OSError) as exc:
        raise SystemExit(f"Could not save symbols: {exc}") from exc
    print(f"Saved {len(symbols)} symbols to {args.output}")


if __name__ == "__main__":
    main()
