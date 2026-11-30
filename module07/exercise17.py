"""Run independent MongoDB queries concurrently with AsyncMongoClient."""

import asyncio

from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import PyMongoError

if __package__:
    from .common import database_name, make_async_client, print_documents, run_cli
else:
    from common import database_name, make_async_client, print_documents, run_cli


async def continent_sizes(
    countries: AsyncCollection, names: list[str]
) -> dict[str, int]:
    async with asyncio.TaskGroup() as group:
        tasks = {name: group.create_task(countries.count_documents({"continent": name}))
                 for name in names}
    return {name: task.result() for name, task in tasks.items()}


async def main() -> None:
    async with make_async_client() as client:
        await client.admin.command("ping")
        countries = client[database_name()]["countries"]
        print(await continent_sizes(countries, ["Asia", "Europe", "Africa"]))
        # find() creates a cursor synchronously; fetching its documents awaits I/O.
        async for country in countries.find({"continent": "Europe"}).sort("_id", 1).limit(2):
            print_documents([country])
        cursor = await countries.aggregate([
            {"$group": {"_id": "$continent", "total": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
        ])
        async with cursor:
            async for row in cursor:
                print_documents([row])


def cli() -> None:
    # Unwrap the TaskGroup's database failures into a readable CLI failure.
    try:
        asyncio.run(main())
    except* PyMongoError as errors:
        for error in errors.exceptions:
            print(f"Async operation failed: {type(error).__name__}")
        raise SystemExit(1)


if __name__ == "__main__":
    run_cli(cli)
