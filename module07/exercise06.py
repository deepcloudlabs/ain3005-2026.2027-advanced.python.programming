"""Apply a guarded $inc atomically and return the updated account."""

from pymongo import ReturnDocument
from pymongo.collection import Collection

if __package__:
    from .common import database, print_documents, run_cli
else:
    from common import database, print_documents, run_cli


def withdraw(accounts: Collection, iban: str, amount: int) -> dict | None:
    if type(amount) is not int or amount <= 0:
        raise ValueError("amount must be a positive integer in minor units")
    return accounts.find_one_and_update(
        {"_id": iban, "status": "ACTIVE", "balance": {"$gte": amount}},
        {"$inc": {"balance": -amount}, "$currentDate": {"updated_at": True}},
        return_document=ReturnDocument.AFTER,
    )


def main() -> None:
    with database() as db:
        account = withdraw(db["accounts"], "BE62557728181161", 50)
        if account is None:
            print("Account missing, inactive, or insufficient balance; nothing changed.")
        else:
            print_documents([account])
            print("Every successful run withdraws another 50 minor units.")


if __name__ == "__main__":
    run_cli(main)
