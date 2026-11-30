"""Separate a small customer domain model from MongoDB persistence."""

from dataclasses import asdict, dataclass

from pymongo.collection import Collection

if __package__:
    from .common import database, run_cli
else:
    from common import database, run_cli


@dataclass(frozen=True)
class Customer:
    identity: str
    name: str
    city: str


class CustomerRepository:
    def __init__(self, customers: Collection) -> None:
        self._customers = customers

    def save(self, customer: Customer) -> bool:
        document = asdict(customer)
        document["_id"] = document.pop("identity")
        result = self._customers.replace_one(
            {"_id": customer.identity}, document, upsert=True)
        return result.upserted_id is not None

    def get(self, identity: str) -> Customer | None:
        doc = self._customers.find_one({"_id": identity})
        if doc is None:
            return None
        return Customer(identity=doc["_id"], name=doc["name"], city=doc["city"])

    def delete(self, identity: str) -> bool:
        return self._customers.delete_one({"_id": identity}).deleted_count == 1


def main() -> None:
    with database() as db:
        repository = CustomerRepository(db["repository_customers"])
        print(f"Inserted: {repository.save(Customer('demo', 'Ada', 'London'))}")
        print(repository.get("demo"))
        print(f"Deleted: {repository.delete('demo')}")
        print(f"After deletion: {repository.get('demo')}")


if __name__ == "__main__":
    run_cli(main)
