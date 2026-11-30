"""Inspect server topology, database metadata, and collections."""

if __package__:
    from .common import database, run_cli
else:
    from common import database, run_cli


def main() -> None:
    with database() as db:
        hello = db.client.admin.command("hello")
        topology = ("sharded router" if hello.get("msg") == "isdbgrid"
                    else "replica set" if hello.get("setName") else "standalone")
        print(f"Connected to {topology}; course database: {db.name}")
        print(f"Course collections: {sorted(db.list_collection_names())}")
        # Metadata permissions may be narrower than CRUD permissions on Atlas.
        for info in db.client.list_databases():
            print(f"{info['name']}: {info.get('sizeOnDisk', 0) // 1024} KiB")


if __name__ == "__main__":
    run_cli(main)
