"""Insert the missing sample accounts with insert_many and inspect its result."""

from pymongo.collection import Collection

if __package__:
    from .common import database, run_cli, sample_data
else:
    from common import database, run_cli, sample_data


def insert_accounts(accounts: Collection) -> list[str]:
    documents = sample_data()["accounts"]
    existing = {doc["_id"] for doc in accounts.find(
        {"_id": {"$in": [doc["_id"] for doc in documents]}}, {"_id": 1})}
    missing = [doc for doc in documents if doc["_id"] not in existing]
    # This convenience check makes sequential classroom reruns harmless.
    # Concurrent seeders can still race; seed.py demonstrates atomic upserts.
    if not missing:
        return []
    return accounts.insert_many(missing, ordered=True).inserted_ids


def main() -> None:
    with database() as db:
        ids = insert_accounts(db["accounts"])
        print(f"Inserted {len(ids)} accounts: {ids}")
        print(f"Total accounts: {db['accounts'].count_documents({})}")


if __name__ == "__main__":
    run_cli(main)
