"""Insert missing fixtures; --reset restores only the bundled sample IDs."""

import argparse

from pymongo.database import Database

if __package__:
    from .common import database, print_documents, run_cli, sample_data
else:
    from common import database, print_documents, run_cli, sample_data


def seed_database(db: Database, *, reset: bool = False) -> dict[str, int]:
    inserted: dict[str, int] = {}
    for name, documents in sample_data().items():
        inserted[name] = 0
        for document in documents:
            if reset:
                result = db[name].replace_one(
                    {"_id": document["_id"]}, document, upsert=True)
            else:
                result = db[name].update_one(
                    {"_id": document["_id"]}, {"$setOnInsert": document}, upsert=True)
            inserted[name] += result.upserted_id is not None
    return inserted


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true",
                        help="replace bundled IDs with their original fixture values")
    args = parser.parse_args()
    with database() as db:
        print(f"Database: {db.name}; reset sample IDs: {args.reset}")
        print_documents([seed_database(db, reset=args.reset)])


if __name__ == "__main__":
    run_cli(main)
