"""Offline doubles and an explicit opt-in fixture for a real MongoDB server."""

import os
from uuid import uuid4

import mongomock
import pytest
from pymongo import MongoClient

from module07.seed import seed_database


@pytest.fixture
def sample_db():
    client = mongomock.MongoClient(tz_aware=True)
    db = client["exercise_tests"]
    seed_database(db)
    yield db
    client.close()


@pytest.fixture
def live_db():
    uri = os.getenv("MONGODB_TEST_URI")
    if not uri:
        pytest.skip("set MONGODB_TEST_URI to run real-server integration tests")
    # Never use MONGODB_DATABASE for tests. Own a unique database, including cleanup.
    name = "ain3005_test_" + uuid4().hex
    with MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True) as client:
        client.admin.command("ping")  # An explicitly configured but down server fails.
        try:
            db = client[name]
            seed_database(db)
            yield db
        finally:
            client.drop_database(name)
