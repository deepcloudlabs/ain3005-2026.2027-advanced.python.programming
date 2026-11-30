"""Connection settings and fixture loading shared by the MongoDB exercises."""

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from bson import json_util
from pymongo import AsyncMongoClient, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

DATA_FILE = Path(__file__).resolve().parent / "resources" / "sample_data.json"


def database_name() -> str:
    return os.getenv("MONGODB_DATABASE", "ain3005_module07")


def connection_options() -> dict[str, Any]:
    return {
        "host": os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017"),
        "serverSelectionTimeoutMS": 3_000,
        "connectTimeoutMS": 3_000,
        "socketTimeoutMS": 5_000,
        "tz_aware": True,
        "appname": "ain3005-module07",
    }


def make_client() -> MongoClient:
    return MongoClient(**connection_options())


def make_async_client() -> AsyncMongoClient:
    return AsyncMongoClient(**connection_options())


@contextmanager
def database() -> Iterator[Database]:
    with make_client() as client:
        client.admin.command("ping")  # Fail promptly instead of at the first query.
        yield client[database_name()]


def sample_data() -> dict[str, list[dict[str, Any]]]:
    # Extended JSON preserves dates and decimals. A fresh object on every call.
    return json_util.loads(
        DATA_FILE.read_text(encoding="utf-8"),
        json_options=json_util.JSONOptions(tz_aware=True),
    )


def print_documents(documents) -> None:
    for document in documents:
        print(json_util.dumps(document, ensure_ascii=False))


def run_cli(main: Callable[[], None]) -> None:
    try:
        main()
    except PyMongoError as exc:
        # Do not echo connection strings or credentials in an error message.
        raise SystemExit(
            f"MongoDB operation failed ({type(exc).__name__}, code={getattr(exc, 'code', None)}). "
            "Check the server, MONGODB_URI, and permissions; see module07/README.md."
        ) from None
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
