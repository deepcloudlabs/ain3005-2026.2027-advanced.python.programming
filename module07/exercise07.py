"""Preview a targeted delete; --apply removes only closed, zero-balance accounts."""

import argparse

from pymongo.collection import Collection

if __package__:
    from .common import database, print_documents, run_cli
else:
    from common import database, print_documents, run_cli

DELETE_FILTER = {"status": "CLOSED", "balance": 0}


def delete_closed_empty(accounts: Collection) -> int:
    return accounts.delete_many(DELETE_FILTER).deleted_count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    with database() as db:
        accounts = db["accounts"]
        print_documents(accounts.find(DELETE_FILTER))
        if args.apply:
            print(f"Deleted: {delete_closed_empty(accounts)}")
        else:
            print("Preview only. Use --apply after inspecting the filter and documents.")


if __name__ == "__main__":
    run_cli(main)
