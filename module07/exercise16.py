"""Compare explain statistics and create compound, unique, partial, and TTL indexes."""

from pymongo.collection import Collection

if __package__:
    from .common import database, run_cli
else:
    from common import database, run_cli


def plan_summary(plan: dict) -> str:
    """Collect scan stages, including plans with branching or SBE wrappers."""
    stages: set[str] = set()
    indexes: set[str] = set()

    def visit(value) -> None:
        if isinstance(value, dict):
            if "stage" in value:
                stages.add(str(value["stage"]))
            if "indexName" in value:
                indexes.add(str(value["indexName"]))
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    # Only winning/executed plans, never rejectedPlans.
    stats = plan["executionStats"]
    visit(stats.get("executionStages", {}))
    visit(plan.get("queryPlanner", {}).get("winningPlan", {}))
    return (f"stages={','.join(sorted(stages)) or '?'} "
            f"indexes={','.join(sorted(indexes)) or '-'} "
            f"keys={stats['totalKeysExamined']} docs={stats['totalDocsExamined']} "
            f"returned={stats['nReturned']}")


def explain(countries: Collection, hint) -> dict:
    return countries.database.command(
        "explain",
        {"find": countries.name, "filter": {"continent": "Europe"},
         "projection": {"_id": 0, "continent": 1, "population": 1},
         "sort": {"population": -1}, "hint": hint},
        verbosity="executionStats",
    )


def main() -> None:
    with database() as db:
        countries = db["countries"]
        print("Forced collection scan:", plan_summary(explain(countries, {"$natural": 1})))
        index = countries.create_index(
            [("continent", 1), ("population", -1)], name="continent_population")
        print("Forced covered index:", plan_summary(explain(countries, index)))
        db["index_users"].create_index("email", unique=True)
        db["index_users"].create_index(
            "phone", unique=True,
            partialFilterExpression={"phone": {"$type": "string"}})
        db["index_sessions"].create_index("created_at", expireAfterSeconds=3600)
        print("TTL requires a BSON date; expiry is background work, not immediate.")
        print("Hints are for this comparison. Remove them to observe the optimizer.")


if __name__ == "__main__":
    run_cli(main)
