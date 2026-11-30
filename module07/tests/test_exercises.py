"""Verify CRUD outcomes with a fake; BSON round trips use the real driver."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from bson import Decimal128, ObjectId

from module07.common import sample_data
from module07.exercise02 import insert_accounts
from module07.exercise04 import find_accounts
from module07.exercise05 import flag_inactive
from module07.exercise06 import withdraw
from module07.exercise07 import delete_closed_empty
from module07.exercise09 import parse_object_id, round_trip
from module07.exercise11 import queries
from module07.exercise12 import next_page
from module07.exercise13 import continent_pipeline, genre_pipeline
from module07.exercise14 import orders_with_customers
from module07.exercise16 import plan_summary
from module07.exercise18 import Customer, CustomerRepository
from module07.seed import seed_database


def test_seed_rerun_preserves_edits_and_reset_only_restores_fixture_ids(sample_db):
    accounts = sample_db["accounts"]
    first = sample_data()["accounts"][0]
    accounts.update_one({"_id": first["_id"]}, {"$set": {"balance": 7}})
    accounts.insert_one({"_id": "my-extra", "balance": 99, "status": "ACTIVE"})
    assert sum(seed_database(sample_db).values()) == 0
    assert accounts.find_one({"_id": first["_id"]})["balance"] == 7
    seed_database(sample_db, reset=True)
    assert accounts.find_one({"_id": first["_id"]}) == first
    assert accounts.find_one({"_id": "my-extra"})["balance"] == 99


def test_insert_many_is_repeatable(sample_db):
    accounts = sample_db["fresh_accounts"]
    assert len(insert_accounts(accounts)) == 6
    assert insert_accounts(accounts) == []
    assert accounts.count_documents({}) == 6


def test_filter_projection_and_sort(sample_db):
    rows = find_accounts(sample_db["accounts"])
    assert [row["balance"] for row in rows] == [6_000_000, 5_000_000, 3_000_000]
    assert all(row["status"] in {"CLOSED", "BLOCKED"} for row in rows)


def test_set_distinguishes_matched_from_modified(sample_db):
    first = flag_inactive(sample_db["accounts"])
    second = flag_inactive(sample_db["accounts"])
    assert (first.matched_count, first.modified_count) == (4, 4)
    assert (second.matched_count, second.modified_count) == (4, 0)


def test_guarded_withdrawal_rejects_inactive_and_overdrawn_accounts(sample_db):
    accounts = sample_db["accounts"]
    iban = "BE62557728181161"
    assert withdraw(accounts, iban, 50)["balance"] == 999_950
    assert withdraw(accounts, iban, 1_000_000) is None
    assert withdraw(accounts, "BE13549886475839", 50) is None
    assert withdraw(accounts, "missing", 50) is None
    assert accounts.find_one({"_id": iban})["balance"] == 999_950


@pytest.mark.parametrize("amount", [0, -1, True, 0.5])
def test_withdrawal_validates_before_writing(sample_db, amount):
    with pytest.raises(ValueError):
        withdraw(sample_db["accounts"], "BE62557728181161", amount)


def test_deletion_preserves_funded_and_active_accounts(sample_db):
    accounts = sample_db["accounts"]
    accounts.insert_many([
        {"_id": "empty-closed", "balance": 0, "status": "CLOSED"},
        {"_id": "empty-active", "balance": 0, "status": "ACTIVE"},
    ])
    assert delete_closed_empty(accounts) == 1
    assert accounts.count_documents({}) == 7
    assert accounts.find_one({"_id": "empty-active"}) is not None
    assert delete_closed_empty(accounts) == 0


def test_bson_preserves_precision_and_normalizes_dates():
    original, restored = round_trip()
    assert restored["price"] == Decimal128(Decimal("19.99"))
    assert restored["tags"] == ["mongo", "python"]
    assert restored["created"] == datetime(2024, 3, 1, 9, 30, 15, 123000, tzinfo=UTC)
    assert restored["avatar"] == original["avatar"]
    assert isinstance(restored["_id"], ObjectId)
    assert parse_object_id(str(restored["_id"])) == restored["_id"]
    with pytest.raises(ValueError):
        parse_object_id("not-an-object-id")


def test_queries_require_one_matching_array_element(sample_db):
    results = queries(sample_db)
    assert [row["year"] for row in results["1970s movies"]] == [1979, 1975]
    assert [row["name"] for row in results["Five-letter countries"]] == [
        "Chile", "China", "Egypt", "Japan", "Spain"]
    assert results["Ankara above five million"] == []


def test_keyset_pagination_handles_equal_populations_and_final_page(sample_db):
    countries = sample_db["countries"]
    seen = []
    after = None
    while page := next_page(countries, size=1, after=after):
        seen.extend(row["_id"] for row in page)
        after = page[-1]
    assert seen == ["FRA", "GBR", "ESP"]
    assert next_page(countries, minimum=61_000_000) == []
    with pytest.raises(ValueError):
        next_page(countries, size=0)


def test_aggregation_computes_results_from_fixture_documents(sample_db):
    continents = list(sample_db["countries"].aggregate(continent_pipeline()))
    assert sum(row["countries"] for row in continents) == 8
    assert sum(row["people"] for row in continents) == sum(
        row["population"] for row in sample_data()["countries"])
    genres = list(sample_db["movies"].aggregate(genre_pipeline()))
    assert genres[0] == {"_id": "Sci-Fi", "movies": 3}


def test_lookup_keeps_orders_with_missing_customers(sample_db):
    sample_db["customers"].delete_one({"_id": "C01"})
    rows = list(sample_db["orders"].aggregate(orders_with_customers()))
    assert [row["_id"] for row in rows] == [1001, 1002, 1003]
    assert rows[0]["customer"] == "(missing customer)"
    assert rows[1]["customer"] == "Deniz"


def test_plan_summary_handles_branching_plans_and_ignores_rejected_indexes():
    plan = {
        "executionStats": {"totalKeysExamined": 3, "totalDocsExamined": 0, "nReturned": 3,
                           "executionStages": {"stage": "OR", "inputStages": [
                               {"stage": "IXSCAN", "indexName": "used"}]}},
        "queryPlanner": {"rejectedPlans": [{"stage": "IXSCAN", "indexName": "unused"}]},
    }
    summary = plan_summary(plan)
    assert "IXSCAN" in summary and "indexes=used" in summary
    assert "unused" not in summary and "docs=0" in summary


def test_repository_round_trip_and_missing_values(sample_db):
    repo = CustomerRepository(sample_db["repository_customers"])
    customer = Customer("x", "Ada", "London")
    assert repo.get("missing") is None
    assert repo.save(customer) is True
    assert repo.save(Customer("x", "Ada", "Istanbul")) is False
    assert repo.get("x") == Customer("x", "Ada", "Istanbul")
    assert repo.delete("x") is True
    assert repo.delete("x") is False
