"""Use $set and distinguish matched_count from modified_count on repeat runs."""

from pymongo.collection import Collection
from pymongo.results import UpdateResult

if __package__:
    from .common import database, run_cli
else:
    from common import database, run_cli


def flag_inactive(accounts: Collection) -> UpdateResult:
    # Preserve balances: an inactive account can still hold money.
    return accounts.update_many(
        {"status": {"$in": ["BLOCKED", "CLOSED"]}},
        {"$set": {"review_required": True}},
    )


def main() -> None:
    with database() as db:
        for run in (1, 2):
            result = flag_inactive(db["accounts"])
            print(f"Run {run}: matched={result.matched_count}, modified={result.modified_count}")


if __name__ == "__main__":
    run_cli(main)
