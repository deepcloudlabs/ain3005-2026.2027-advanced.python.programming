"""Aggregate country populations and unwind movie genres on the server."""

if __package__:
    from .common import database, print_documents, run_cli
else:
    from common import database, print_documents, run_cli


def continent_pipeline() -> list[dict]:
    return [
        {"$match": {"population": {"$gt": 0}}},
        {"$sort": {"name": 1}},
        {"$group": {"_id": "$continent", "countries": {"$sum": 1},
                    "people": {"$sum": "$population"}, "names": {"$push": "$name"}}},
        {"$sort": {"people": -1, "_id": 1}},
    ]


def genre_pipeline() -> list[dict]:
    return [
        {"$unwind": "$genres"},
        {"$group": {"_id": "$genres.name", "movies": {"$sum": 1}}},
        {"$sort": {"movies": -1, "_id": 1}},
    ]


def main() -> None:
    with database() as db:
        print("Countries per continent")
        print_documents(db["countries"].aggregate(continent_pipeline()))
        print("Movies per genre")
        print_documents(db["movies"].aggregate(genre_pipeline()))


if __name__ == "__main__":
    run_cli(main)
