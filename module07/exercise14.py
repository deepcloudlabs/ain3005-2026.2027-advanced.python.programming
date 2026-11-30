"""Join referenced customers while keeping order items embedded."""

if __package__:
    from .common import database, print_documents, run_cli
else:
    from common import database, print_documents, run_cli


def orders_with_customers() -> list[dict]:
    return [
        {"$match": {"status": "shipped"}},
        {"$lookup": {"from": "customers", "localField": "customer_id",
                     "foreignField": "_id", "as": "customer"}},
        {"$unwind": {"path": "$customer", "preserveNullAndEmptyArrays": True}},
        {"$project": {"_id": 1, "items": 1,
                      "customer": {"$ifNull": ["$customer.name", "(missing customer)"]}}},
        {"$sort": {"_id": 1}},
    ]


def main() -> None:
    with database() as db:
        print_documents(db["orders"].aggregate(orders_with_customers()))
        print("Customer _id already has an index. No foreign key is enforced.")
        print("Items are bounded and belong to one order; customers are shared.")


if __name__ == "__main__":
    run_cli(main)
