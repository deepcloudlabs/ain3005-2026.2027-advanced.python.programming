"""Exercise HTTP contracts through FastAPI with an async collection double."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import mongomock
import pytest
from fastapi.testclient import TestClient
from pymongo.errors import ConnectionFailure

from module07 import exercise08 as api
from module07.exercise17 import continent_sizes


class AsyncCursorDouble:
    def __init__(self, cursor):
        self.cursor = cursor

    def sort(self, *args):
        self.cursor.sort(*args)
        return self

    def skip(self, count):
        self.cursor.skip(count)
        return self

    def limit(self, count):
        self.cursor.limit(count)
        return self

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self.cursor)
        except StopIteration:
            raise StopAsyncIteration from None


@pytest.fixture
def api_client(monkeypatch):
    collection = mongomock.MongoClient()["tests"]["employees"]
    async_collection = SimpleNamespace(
        insert_one=AsyncMock(side_effect=collection.insert_one),
        find_one=AsyncMock(side_effect=collection.find_one),
        replace_one=AsyncMock(side_effect=collection.replace_one),
        find_one_and_delete=AsyncMock(side_effect=collection.find_one_and_delete),
        find=lambda *args, **kwargs: AsyncCursorDouble(collection.find(*args, **kwargs)),
    )
    client = MagicMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=False)
    client.admin.command = AsyncMock(return_value={"ok": 1})
    client.__getitem__.return_value.__getitem__.return_value = async_collection
    factory = MagicMock(return_value=client)
    monkeypatch.setattr(api, "make_async_client", factory)
    with TestClient(api.app) as http:
        yield http, collection, async_collection
    factory.assert_called_once()
    client.admin.command.assert_awaited_once_with("ping")
    client.__aexit__.assert_awaited_once()


def employee(identity="E01", **updates):
    return {"identity": identity, "fullname": "Ada Lovelace", "salary": 100_000, **updates}


def test_create_read_replace_delete_and_not_found(api_client):
    http, collection, async_collection = api_client
    path = api.PREFIX + "/E01"
    assert http.get(path).status_code == 404
    created = http.post(api.PREFIX, json=employee())
    assert created.status_code == 201
    assert created.json()["identity"] == "E01"
    assert "_id" not in created.json()
    assert collection.find_one({"_id": "E01"})["fullname"] == "Ada Lovelace"
    assert http.get(path).json() == created.json()
    assert http.post(api.PREFIX, json=employee()).status_code == 409
    replacement = http.put(path, json=employee(fullname="Ada", salary=200_000))
    assert replacement.status_code == 200
    assert replacement.json()["salary"] == 200_000
    deleted = http.delete(path)
    assert deleted.status_code == 200 and deleted.json()["fullname"] == "Ada"
    assert http.delete(path).status_code == 404
    assert http.put(path, json=employee()).status_code == 404
    async_collection.insert_one.assert_awaited()


def test_list_returns_json_array_and_applies_stable_pagination(api_client):
    http, _, _ = api_client
    for identity in ["E03", "E01", "E02"]:
        assert http.post(api.PREFIX, json=employee(identity)).status_code == 201
    response = http.get(api.PREFIX, params={"skip": 1, "limit": 1})
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert [row["identity"] for row in response.json()] == ["E02"]
    assert http.get(api.PREFIX, params={"skip": 10}).json() == []


@pytest.mark.parametrize("params", [{"skip": -1}, {"limit": 0}, {"limit": 101}])
def test_pagination_validation(api_client, params):
    assert api_client[0].get(api.PREFIX, params=params).status_code == 422


@pytest.mark.parametrize("changes", [
    {"identity": " "}, {"fullname": ""}, {"salary": -1},
    {"salary": 1.5}, {"salary": True}, {"unexpected": "field"},
])
def test_employee_validation_rejects_bad_data(api_client, changes):
    http, collection, _ = api_client
    assert http.post(api.PREFIX, json=employee(**changes)).status_code == 422
    assert collection.count_documents({}) == 0


def test_identity_cannot_change(api_client):
    http, _, _ = api_client
    http.post(api.PREFIX, json=employee())
    assert http.put(api.PREFIX + "/E01", json=employee("E02")).status_code == 400


def test_database_failure_becomes_503(api_client):
    http, _, collection = api_client
    collection.find_one.side_effect = ConnectionFailure("private server details")
    response = http.get(api.PREFIX + "/E01")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_client_context_closes_when_application_body_fails(monkeypatch):
    client = MagicMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=False)
    client.admin.command = AsyncMock()
    monkeypatch.setattr(api, "make_async_client", lambda: client)

    async def fail():
        async with api.lifespan(api.app):
            raise RuntimeError("failure during application lifespan")

    with pytest.raises(RuntimeError):
        asyncio.run(fail())
    client.__aexit__.assert_awaited_once()


def test_async_counts_are_awaited_and_mapped_to_their_continents():
    async def count(query):
        return {"Asia": 3, "Europe": 3, "Africa": 1}[query["continent"]]

    collection = SimpleNamespace(count_documents=AsyncMock(side_effect=count))
    assert asyncio.run(continent_sizes(collection, ["Asia", "Europe", "Africa"])) == {
        "Asia": 3, "Europe": 3, "Africa": 1}
    assert collection.count_documents.await_count == 3
