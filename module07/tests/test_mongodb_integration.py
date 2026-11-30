"""Real-server checks for features mongomock cannot validate faithfully."""

import asyncio
import os
from datetime import UTC, datetime

import pytest
from pymongo import AsyncMongoClient
from pymongo.errors import DuplicateKeyError, WriteError

from module07.exercise03 import SOURCE, TARGET, transfer
from module07.exercise10 import ensure_students
from module07.exercise12 import next_page
from module07.exercise15 import sales_dashboard
from module07.exercise16 import explain
from module07.exercise17 import continent_sizes

pytestmark = pytest.mark.mongodb


def test_server_enforces_schema_for_inserts_and_updates(live_db):
    students = ensure_students(live_db)
    students.insert_one({"_id": "valid", "name": "Ada", "year": 2, "gpa": 3.7})
    with pytest.raises(WriteError) as invalid:
        students.insert_one({"name": "Bob", "year": 7})
    assert invalid.value.code == 121
    with pytest.raises(WriteError):
        students.update_one({"_id": "valid"}, {"$set": {"gpa": 5}})
    assert students.find_one({"_id": "valid"})["gpa"] == 3.7
    ensure_students(live_db)  # Existing-collection collMod path.


def test_server_dashboard_date_boundaries_and_order_counts(live_db):
    pipeline = sales_dashboard(datetime(2023, 4, 1, tzinfo=UTC),
                               datetime(2023, 5, 1, tzinfo=UTC))
    result = next(live_db["orders"].aggregate(pipeline))
    assert result["monthly"] == [
        {"_id": datetime(2023, 4, 1, tzinfo=UTC), "revenue": 270, "orders": 2}]
    assert result["categories"] == [
        {"_id": "Electronics", "revenue": 200},
        {"_id": "Stationery", "revenue": 70},
    ]
    assert sum(row["orders"] for row in result["customers"]) == 2
    assert result["order_values"] == [{"_id": 0, "orders": 1}, {"_id": 200, "orders": 1}]


def test_server_explain_and_covered_query(live_db):
    countries = live_db["countries"]
    scanned = explain(countries, {"$natural": 1})["executionStats"]
    name = countries.create_index([("continent", 1), ("population", -1)])
    indexed = explain(countries, name)["executionStats"]
    assert scanned["totalDocsExamined"] == 8
    assert indexed["nReturned"] == scanned["nReturned"] == 3
    assert indexed["totalDocsExamined"] == 0


def test_server_unique_partial_and_ttl_index_metadata(live_db):
    users = live_db["users"]
    users.create_index("email", unique=True)
    users.create_index("phone", unique=True,
                       partialFilterExpression={"phone": {"$type": "string"}})
    users.insert_many([{"email": "a@example.test"}, {"email": "b@example.test"}])
    with pytest.raises(DuplicateKeyError):
        users.insert_one({"email": "a@example.test"})
    users.update_one({"email": "a@example.test"}, {"$set": {"phone": "123"}})
    with pytest.raises(DuplicateKeyError):
        users.update_one({"email": "b@example.test"}, {"$set": {"phone": "123"}})
    sessions = live_db["sessions"]
    name = sessions.create_index("created_at", expireAfterSeconds=3600)
    assert sessions.index_information()[name]["expireAfterSeconds"] == 3600


def test_server_keyset_pages_preserve_ties(live_db):
    first = next_page(live_db["countries"], size=1)
    second = next_page(live_db["countries"], size=1, after=first[-1])
    assert first[0]["_id"] == "FRA" and second[0]["_id"] == "GBR"


def test_transaction_commit_and_rollback(live_db):
    hello = live_db.client.admin.command("hello")
    if not (hello.get("setName") or hello.get("msg") == "isdbgrid"):
        pytest.skip("transactions require a replica set or sharded cluster")
    accounts = live_db["accounts"]
    transfer(live_db.client, accounts, SOURCE, TARGET, 50)
    assert accounts.find_one({"_id": SOURCE})["balance"] == 999_950
    assert accounts.find_one({"_id": TARGET})["balance"] == 4_000_050
    with pytest.raises(ValueError, match="target"):
        transfer(live_db.client, accounts, SOURCE, "missing", 50)
    assert accounts.find_one({"_id": SOURCE})["balance"] == 999_950
    with pytest.raises(ValueError, match="insufficient"):
        transfer(live_db.client, accounts, SOURCE, TARGET, 1_000_000)
    assert accounts.find_one({"_id": TARGET})["balance"] == 4_000_050


def test_async_driver_queries_the_same_database(live_db):
    async def run():
        async with AsyncMongoClient(os.environ["MONGODB_TEST_URI"],
                                    serverSelectionTimeoutMS=3000) as client:
            countries = client[live_db.name]["countries"]
            counts = await continent_sizes(countries, ["Europe", "Asia"])
            cursor = await countries.aggregate([{"$count": "total"}])
            rows = await cursor.to_list()
            return counts, rows

    counts, rows = asyncio.run(run())
    assert counts == {"Europe": 3, "Asia": 3}
    assert rows == [{"total": 8}]
