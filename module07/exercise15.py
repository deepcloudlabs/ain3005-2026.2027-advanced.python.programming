"""Build a sales report with date ranges, computed totals, facets, and buckets."""

from datetime import UTC, datetime

if __package__:
    from .common import database, print_documents, run_cli
else:
    from common import database, print_documents, run_cli


def sales_dashboard(start: datetime, end: datetime) -> list[dict]:
    if start.tzinfo is None or end.tzinfo is None or start >= end:
        raise ValueError("use an increasing range of timezone-aware dates")
    return [
        {"$match": {"status": "shipped", "order_date": {"$gte": start, "$lt": end}}},
        {"$set": {"total": {"$sum": {"$map": {
            "input": "$items", "as": "item",
            "in": {"$multiply": ["$$item.price", "$$item.quantity"]},
        }}}}},
        {"$facet": {
            "monthly": [
                {"$group": {
                    "_id": {"$dateTrunc": {"date": "$order_date", "unit": "month"}},
                    "revenue": {"$sum": "$total"}, "orders": {"$sum": 1},
                }},
                {"$sort": {"_id": 1}},
            ],
            "customers": [
                {"$group": {"_id": "$customer_id", "spent": {"$sum": "$total"},
                            "orders": {"$sum": 1}}},
                {"$sort": {"spent": -1, "_id": 1}},
            ],
            "categories": [
                {"$unwind": "$items"},
                {"$group": {"_id": "$items.category", "revenue": {"$sum": {
                    "$multiply": ["$items.price", "$items.quantity"],
                }}}},
                {"$sort": {"revenue": -1, "_id": 1}},
            ],
            "order_values": [
                {"$bucket": {"groupBy": "$total", "boundaries": [0, 100, 200, 500],
                             "default": "other", "output": {"orders": {"$sum": 1}}}},
            ],
        }},
    ]


def main() -> None:
    with database() as db:
        print("April 2023 shipped orders; amounts are integer minor units.")
        print_documents(db["orders"].aggregate(sales_dashboard(
            datetime(2023, 4, 1, tzinfo=UTC), datetime(2023, 5, 1, tzinfo=UTC))))
        # Compute one total per order BEFORE grouping: after $unwind,
        # $sum: 1 would count line items, not orders.


if __name__ == "__main__":
    run_cli(main)
