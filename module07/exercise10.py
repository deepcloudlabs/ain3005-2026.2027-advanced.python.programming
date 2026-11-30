"""Enforce a student schema on the server and inspect a validation failure."""

from pymongo.database import Database
from pymongo.errors import WriteError

if __package__:
    from .common import database, run_cli
else:
    from common import database, run_cli

STUDENT_SCHEMA = {
    "bsonType": "object",
    "required": ["name", "year", "gpa"],
    "properties": {
        "name": {"bsonType": "string", "minLength": 1},
        "year": {"bsonType": "int", "minimum": 1, "maximum": 4},
        "gpa": {"bsonType": "number", "minimum": 0, "maximum": 4},
        "subjects": {"bsonType": "array", "items": {"bsonType": "string"}},
    },
}


def ensure_students(db: Database):
    options = {"validator": {"$jsonSchema": STUDENT_SCHEMA},
               "validationLevel": "strict", "validationAction": "error"}
    if "students" in db.list_collection_names():
        db.command("collMod", "students", **options)
    else:
        db.create_collection("students", **options)
    return db["students"]


def main() -> None:
    with database() as db:
        students = ensure_students(db)
        students.replace_one(
            {"_id": "student-valid"},
            {"_id": "student-valid", "name": "Ada", "year": 2, "gpa": 3.7,
             "subjects": ["Python", "Databases"]},
            upsert=True,
        )
        try:
            students.replace_one(
                {"_id": "student-invalid"},
                {"_id": "student-invalid", "name": "Bob", "year": 7},
                upsert=True,
            )
        except WriteError as exc:
            if exc.code != 121:
                raise
            print(f"Rejected invalid student: code={exc.code}")
        else:
            raise RuntimeError("The server unexpectedly accepted an invalid student")


if __name__ == "__main__":
    run_cli(main)
