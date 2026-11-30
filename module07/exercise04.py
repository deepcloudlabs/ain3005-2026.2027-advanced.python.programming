"""Filter, project, sort, and count accounts with one reusable predicate."""

from pymongo.collection import Collection

if __package__:
    from .common import database, print_documents, run_cli
else:
    from common import database, print_documents, run_cli


def account_filter(minimum: int = 3_000_000) -> dict:
    return {"status": {"$in": ["CLOSED", "BLOCKED"]}, "balance": {"$gte": minimum}}


def find_accounts(accounts: Collection, minimum: int = 3_000_000) -> list[dict]:
    return list(accounts.find(account_filter(minimum), {"balance": 1, "status": 1})
                .sort([("balance", -1), ("_id", 1)]))


def main() -> None:
    with database() as db:
        accounts = db["accounts"]
        print(f"Matching accounts: {accounts.count_documents(account_filter())}")
        print_documents(find_accounts(accounts))


if __name__ == "__main__":
    run_cli(main)
