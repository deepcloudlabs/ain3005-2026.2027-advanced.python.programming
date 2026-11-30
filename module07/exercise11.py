"""Query ranges, regular expressions, nested arrays, and same-element matches."""

import re

from pymongo.database import Database

if __package__:
    from .common import database, print_documents, run_cli
else:
    from common import database, print_documents, run_cli


def queries(db: Database) -> dict[str, list[dict]]:
    return {
        "1970s movies": list(db["movies"].find(
            {"year": {"$gte": 1970, "$lt": 1980}},
            {"_id": 0, "title": 1, "year": 1}).sort([("year", -1), ("title", 1)])),
        "Multiple directors": list(db["movies"].find(
            {"directors.1": {"$exists": True}}, {"_id": 0, "title": 1}).sort("title", 1)),
        "Five-letter countries": list(db["countries"].find(
            {"name": re.compile(r"^.{5}$")}, {"_id": 0, "name": 1}).sort("name", 1)),
        "Ankara above five million": list(db["countries"].find(
            {"cities": {"$elemMatch": {"name": "Ankara", "population": {"$gt": 5_000_000}}}},
            {"_id": 0, "name": 1})),
    }


def main() -> None:
    with database() as db:
        for label, documents in queries(db).items():
            print(f"{label}: {len(documents)}")
            print_documents(documents)
        print(f"Continents: {sorted(db['countries'].distinct('continent'))}")
        # Separate predicates on cities.name and cities.population could match
        # Ankara's name and Istanbul's population. $elemMatch requires ONE city.


if __name__ == "__main__":
    run_cli(main)
