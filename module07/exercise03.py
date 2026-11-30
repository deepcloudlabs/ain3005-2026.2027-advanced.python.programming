"""Transfer between two accounts in a retryable multi-document transaction."""

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

if __package__:
    from .common import database, run_cli
else:
    from common import database, run_cli

SOURCE = "BE62557728181161"
TARGET = "BE32953183352702"


def transfer(
    client: MongoClient, accounts: Collection, source: str, target: str, amount: int
) -> None:
    if source == target or type(amount) is not int or amount <= 0:
        raise ValueError("use different accounts and a positive integer amount")
    hello = client.admin.command("hello")
    if not (hello.get("setName") or hello.get("msg") == "isdbgrid"):
        raise ValueError("Transactions require a replica set; follow README.md setup.")

    def move_money(session) -> None:
        debit = accounts.update_one(
            {"_id": source, "status": "ACTIVE", "balance": {"$gte": amount}},
            {"$inc": {"balance": -amount}},
            session=session,
        )
        if debit.matched_count != 1:
            raise ValueError("source missing, inactive, or insufficient funds")
        credit = accounts.update_one(
            {"_id": target, "status": "ACTIVE"},
            {"$inc": {"balance": amount}},
            session=session,
        )
        if credit.matched_count != 1:
            # Raising here aborts the debit too.
            raise ValueError("target missing or inactive")
        # No print, email, or other external side effects: the callback can retry.

    with client.start_session() as session:
        session.with_transaction(
            move_money,
            read_concern=ReadConcern("snapshot"),
            write_concern=WriteConcern("majority"),
        )


def main() -> None:
    with database() as db:
        transfer(db.client, db["accounts"], SOURCE, TARGET, 50)
        print("Committed transfer of 50 minor units; every run transfers again.")


if __name__ == "__main__":
    run_cli(main)
