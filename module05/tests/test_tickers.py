"""Exercise HTTP errors without depending on a public service."""

import json

import httpx
import pytest

from module05 import common, exercise05, exercise08


def test_resources_and_output_do_not_depend_on_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    symbols = exercise05.get_symbols()
    destination = tmp_path / "nested" / "symbols.json"
    exercise05.save_symbols(symbols, destination)
    assert json.loads(destination.read_text()) == list(common.sample_tickers())


@pytest.mark.parametrize("response", [{"price": "1"}, {"symbol": "BTC", "price": 1}, []])
def test_malformed_ticker_is_rejected(response):
    with pytest.raises(ValueError):
        common.parse_ticker(response, "BTC")


def test_sync_http_checks_status_and_passes_query_parameters(monkeypatch):
    requests = []

    def handle(request):
        requests.append(request)
        return httpx.Response(429, json={"msg": "rate limit"})

    real_client = httpx.Client
    monkeypatch.setattr(common.httpx, "Client",
                        lambda **kwargs: real_client(transport=httpx.MockTransport(handle), **kwargs))
    with pytest.raises(httpx.HTTPStatusError):
        common.get_ticker("BTCUSDT", live=True)
    assert requests[0].url.params["symbol"] == "BTCUSDT"


def test_native_async_http_success(monkeypatch):
    import asyncio

    async def handle(request):
        return httpx.Response(200, json={"symbol": request.url.params["symbol"], "price": "2"})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(exercise08.httpx, "AsyncClient",
                        lambda **kwargs: real_client(transport=httpx.MockTransport(handle), **kwargs))
    assert asyncio.run(exercise08.get_all_tickers(["BTCUSDT"], live=True)) == [
        {"symbol": "BTCUSDT", "price": "2"}]
