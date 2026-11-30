"""Explore countries with stable sorting and compound-key range pagination."""

import argparse

from pymongo.collection import Collection

if __package__:
    from .common import database, print_documents, run_cli
else:
    from common import database, print_documents, run_cli


def next_page(
    countries: Collection, *, continent: str = "Europe", minimum: int = 0,
    after: dict | None = None, size: int = 2,
) -> list[dict]:
    if not 1 <= size <= 100 or minimum < 0:
        raise ValueError("size must be 1..100 and minimum non-negative")
    query: dict = {"continent": continent, "population": {"$gte": minimum}}
    if after is not None:
        query["$or"] = [
            {"population": {"$lt": after["population"]}},
            {"population": after["population"], "_id": {"$gt": after["_id"]}},
        ]
    return list(countries.find(query, {"name": 1, "population": 1})
                .sort([("population", -1), ("_id", 1)]).limit(size))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--continent", default="Europe")
    parser.add_argument("--minimum", type=int, default=0)
    parser.add_argument("--size", type=int, default=2)
    args = parser.parse_args()
    with database() as db:
        countries = db["countries"]
        countries.create_index([("continent", 1), ("population", -1), ("_id", 1)])
        after = None
        page_number = 1
        while page := next_page(countries, continent=args.continent,
                                minimum=args.minimum, size=args.size, after=after):
            print(f"Page {page_number}")
            print_documents(page)
            after = page[-1]
            page_number += 1


if __name__ == "__main__":
    run_cli(main)
