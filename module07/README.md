# Module 07: MongoDB Programming in Python

[Course overview](../README.md) · [Module 05](../module05/README.md)

**Lecture notes:** [MongoDB Programming in Python](../lecture-notes/module07-mongodb.programming.in.python.pdf).
Slide numbers below are the printed slide numbers (two slides per PDF page).

The exercises cover connection management, CRUD, BSON, schema design, queries, aggregation, indexes, and async
PyMongo. Existing exercises 01-08 have been refactored; 09-18 extend them to the rest of the lecture.
Importing any exercise creates no database connection and starts no web server.

## Setup

Use Python 3.14+ and MongoDB 8. From the repository root:

```bash
uv sync
```

For pip, activate a virtual environment and run `python -m pip install -r module07/requirements.txt`.
PyMongo supplies the `bson` package; do not install the unrelated package named `bson`.
The dependency floor includes the supported async API introduced in PyMongo 4.13.

### Local server with Docker Compose

The supplied [compose.yaml](compose.yaml) runs a single-node **development replica set**, which supports the
transaction exercise. Docker Desktop/the Docker engine must already be running.

```bash
docker compose -f module07/compose.yaml up -d --wait
docker compose -f module07/compose.yaml exec mongodb mongosh --quiet --eval "rs.initiate()"
docker compose -f module07/compose.yaml exec mongodb mongosh --quiet --eval "db.hello().isWritablePrimary"
```

Run `rs.initiate()` only the first time the data volume is created. Wait until the last command prints `true`.
The health check confirms that the process answers pings; it does not replace replica-set initialization.
A single member enables transactions but provides **no high availability**.

Use direct connection mode because the replica set advertises a container hostname:

```powershell
# PowerShell
$env:MONGODB_URI = "mongodb://127.0.0.1:27017/?replicaSet=rs0&directConnection=true"
$env:MONGODB_DATABASE = "ain3005_module07"
```

```bash
# bash / zsh
export MONGODB_URI='mongodb://127.0.0.1:27017/?replicaSet=rs0&directConnection=true'
export MONGODB_DATABASE=ain3005_module07
```

The port is published only on localhost and the data stays in a named volume.
Stop with `docker compose -f module07/compose.yaml stop`; restart with `start`.
If another MongoDB already owns port 27017, use that server or change the published port and URI.

### Existing local server or Atlas

Without environment variables, examples connect to `mongodb://127.0.0.1:27017` and use the database
`ain3005_module07`. Override `MONGODB_URI` and `MONGODB_DATABASE` for another **course/scratch** database.
Keep credentials in the environment. The database name in these exercises comes from `MONGODB_DATABASE`,
not from the URI's path.

A standalone server supports all examples except exercise 03's transaction. Atlas or another replica set can run
that exercise. Metadata inspection, collection validators, and index creation require the corresponding
permissions. Exercises use three-second connection/server-selection limits and five-second socket timeouts.
A client is reused for the lifetime of each script or API lifespan, then closed.

## Seed data and repeatability

```bash
uv run python module07/exercise01.py
uv run python module07/seed.py
uv run python module07/exercise04.py
```

[resources/sample_data.json](resources/sample_data.json) contains six original accounts, eight countries, four
movies, three customers, and four orders. Country figures are a small historical/illustrative teaching dataset,
**not current statistics or the full world database**; France and the UK intentionally tie for pagination practice.
Dates use Extended JSON and become BSON dates. Account balances, salaries, and order prices use integer minor
units; exercise 09 separately teaches Decimal128.

The default seed uses atomic `$setOnInsert` upserts. Running it again adds missing sample IDs and preserves edits.
To restore the bundled documents after an update or delete exercise:

```bash
uv run python module07/seed.py --reset
```

Reset replaces only the IDs present in the fixture file. It does not drop databases/collections or remove your
additional documents. Schema and index exercises manage their own separate collections. No example connects to
the old `denizbank` or `hrdb` databases by default.

All scripts support both file paths and `python -m module07.exercise04`. Resource paths are independent of the
working directory.

## Exercise map

Run the seed once before exercises that read accounts, countries, movies, customers, or orders. Exercise 09 is
fully offline; 10 and 18 create their own examples; 08 starts an API with an initially empty employee collection.

| Exercise | Lecture slides | Focus and expected result on fresh fixtures | Extend it |
|---|---|---|---|
| [01](exercise01.py) | 17-21, 51-55 | Ping, topology, database sizes, and collection names. | Compare a standalone with the replica set; identify the primary. |
| [02](exercise02.py) | 71-75 | `insert_many` plus result IDs; six accounts on an empty collection, zero added on a rerun. | Explain the race in a read-before-insert check; compare seed.py's upserts. |
| [03](exercise03.py) | 7, 19-21; transaction extension | A retryable transaction transfers 50 minor units between active accounts. Missing target rolls back the debit. | Force an inactive target; verify both balances remain unchanged. |
| [04](exercise04.py) | 76, 114-123 | Filter, projection, sort, and count; balances 6000000, 5000000, 3000000. | Change the lower bound; reuse the same predicate for count and find. |
| [05](exercise05.py) | 77-81 | `$set` flags inactive accounts without erasing balances: matched/modified = 4/4, then 4/0. | Reset, repeat, and explain idempotence. |
| [06](exercise06.py) | 79, 83 | Guarded `find_one_and_update` + `$inc`: source balance becomes 999950. | Withdraw too much; expect `None` and no mutation. |
| [07](exercise07.py) | 86 | Preview closed accounts with zero balance; `--apply` performs the targeted delete. Fresh fixtures match zero. | Insert a separate empty closed demo account and compare deleted counts. |
| [08](exercise08.py) | 87, 171-177 | Validated employee CRUD, async driver, lifespan cleanup, pagination, 404/409/422/503 responses. | Add a department filter without blocking the event loop. |
| [09](exercise09.py) | 91-96, 101-105 | Offline BSON round trip: Decimal128, Int64, binary, tuples becoming lists, UTC millisecond dates, ObjectId. | Try an invalid ObjectId string; explain why a string ID does not equal an ObjectId. |
| [10](exercise10.py) | 97-100 | Create/update a `$jsonSchema` validator; valid student accepted, invalid student rejected with code 121. | Add an email constraint and test invalid updates too. |
| [11](exercise11.py) | 60-67, 115-121 | 1970s range, regex, multiple directors, `$elemMatch`, and distinct continents. | Replace `$elemMatch` with separate dot predicates and explain the false match. |
| [12](exercise12.py) | 122-126 | CLI explorer with keyset pagination and a tie-breaking ID: FRA, GBR, ESP. | Use `--size 1`; verify the population tie loses no document. |
| [13](exercise13.py) | 58-65, 127-140 | `$match`, `$group`, `$push`, `$unwind`, deterministic sort; Sci-Fi appears in three movies. | Compute an average population per continent. |
| [14](exercise14.py) | 31-34, 106-111, 141-142 | `$lookup` joins shared customers; items remain embedded; shipped orders 1001, 1002, 1003. | Remove a customer and observe the explicit missing-customer label. |
| [15](exercise15.py) | 143-158 | Half-open date filter, per-order totals, `$facet`, `$dateTrunc`, categories, `$bucket`. April revenue=270 across two orders. | Include May; distinguish order counts from unwound line-item counts. |
| [16](exercise16.py) | 159-170 | Forced collection scan vs covered compound index; unique, partial, and TTL index definitions. | Remove hints; inspect the optimizer's choice for a tiny dataset. |
| [17](exercise17.py) | 171-177 | Concurrent async counts: Asia=3, Europe=3, Africa=1; async cursor and aggregation iteration. | Add a continent and distinguish cursor creation from a network round trip. |
| [18](exercise18.py) | 87-89 | Dataclass/repository boundary; upsert, load, delete, and missing result. | Add a city query without exposing driver objects to callers. |

Exercise 05 intentionally marks inactive accounts for review instead of zeroing their balances. Exercise 06 uses
an atomic sufficient-funds predicate instead of unconditionally reducing every active account. Exercise 07 only
deletes closed accounts that hold no money. These are focused examples of useful update/delete filters.

To give exercise 07 a matching document, use mongosh on the course database:

```javascript
use ain3005_module07
db.accounts.insertOne({_id: "demo-empty", balance: 0, status: "CLOSED"})
```

Then run `uv run python module07/exercise07.py`, inspect the preview, and run it again with `--apply`.

## Transactions and atomicity

Single-document updates are atomic. Exercise 06 combines the balance check and decrement in the server's update
filter, preventing a read-then-write race. `update_many` is atomic per document, not for the entire batch.

Exercise 03 needs a multi-document transaction because debit and credit must commit together. It passes the
session to every operation and uses snapshot read concern and majority write concern. `with_transaction` may
retry the callback; keep external effects such as messages or prints outside it. Every **successful script run**
transfers another 50 units: callback retry behavior is not business-level idempotency across repeated requests.
Run `seed.py --reset` when you want the original balances.

## Employee API

```bash
uv run python module07/exercise08.py
```

Open [interactive API docs](http://127.0.0.1:8100/docs). The API binds to localhost on port 8100.
Alternatively, from the repository root:

```bash
uv run uvicorn module07.exercise08:app --host 127.0.0.1 --port 8100
```

POST `/hr/api/v1/employees` with:

```json
{
  "identity": "E01",
  "fullname": "Ada Lovelace",
  "salary": 100000,
  "department": "Engineering",
  "fulltime": true
}
```

| Request | Result |
|---|---|
| POST the document | 201 and a JSON object; duplicate identity gives 409 |
| GET `/hr/api/v1/employees/E01` | Employee object or 404 |
| GET `/hr/api/v1/employees?skip=0&limit=20` | JSON array, sorted by identity; actual skip/limit applied |
| PUT `/hr/api/v1/employees/E01` | Full replacement; body identity must match the path |
| DELETE `/hr/api/v1/employees/E01` | Atomically delete and return the employee, or 404 |

Identity and fullname must be non-empty; salary is a non-negative integer in minor units.
Unexpected fields and invalid pagination are rejected with 422. The stored string `_id` maps to public
`identity`; it is not a Pydantic private attribute and requires no ObjectId encoder. Collection-wide responses
are returned as data, not double-encoded JSON strings. The API awaits async PyMongo operations, returns a generic
503 for driver failures, and closes its client when the application exits.

This is a local teaching API without authentication. Keep it on localhost for the exercises.

## Query, aggregation, and indexing checks

- A Python dictionary cannot hold two `year` keys: put `$gte` and `$lt` in one condition.
- `$elemMatch` requires one array element to meet every condition. Separate dot predicates can match different
  elements. The fixture's Ankara/Istanbul populations make that difference visible.
- Keyset pagination orders by population descending and ID ascending. The continuation predicate must use
  both keys in those same directions. Pages are not a frozen snapshot if documents change between requests.
- For April, use `[2023-04-01, 2023-05-01)`. The May-boundary order is excluded, and cancelled orders are filtered.
  Exercise 15 computes one total per order before grouping; unwinding first would inflate order counts.
- Index demos use hints to make collection-scan versus covered-index statistics comparable without dropping
  existing indexes. A covered query excludes `_id` and returns fields present in the index.
- Unique indexes reject duplicate indexed values; a partial index applies only to matching documents.
  A TTL field must contain a BSON date, and deletion is asynchronous background work.

## Practice beyond the worked examples

1. **Architecture** (slides 17-34): sketch a three-member replica set, then a sharded deployment. Explain why the
   supplied one-member setup cannot survive a node failure. Choose a shard key for per-customer order queries.
2. **Validated products** (slides 99-100): adapt exercise 10 for non-negative price/stock and string tags. Demonstrate
   rejection both on insert and update.
3. **Library model** (slide 178): model books, authors, and loans; explain embedding/reference choices and use
   `$lookup` to list overdue loans. Use explicit fixed dates so results remain reproducible.
4. **Index tuning** (slide 178): generate orders with a seeded random generator in a separate collection, then
   compare `executionStats` before/after an index. Measure examined records, not just milliseconds.
5. **Async importer** (slide 178): read several JSON files with `asyncio.to_thread`, validate their shapes, and import
   them with bounded async tasks. Define duplicate handling and report partial failures.

## Tests

```bash
uv run pytest
uv run pytest module07/tests -q
```

Default tests need no server. BSON tests use the real PyMongo codec; CRUD/query tests use mongomock; API tests use
FastAPI's test client and async doubles. These do **not** prove transaction, validator, query-planner, TTL, or advanced
aggregation behavior on MongoDB. Seven opt-in integration tests cover real-server behavior separately.

For a pip-only setup, also install `pytest`, `mongomock`, and `httpx` to run this module's tests.

After starting the local replica set:

```powershell
# PowerShell
$env:MONGODB_TEST_URI = "mongodb://127.0.0.1:27017/?replicaSet=rs0&directConnection=true"
uv run pytest module07/tests -m mongodb -q
```

```bash
# bash / zsh
MONGODB_TEST_URI='mongodb://127.0.0.1:27017/?replicaSet=rs0&directConnection=true' uv run pytest module07/tests -m mongodb -q
```

Each integration test creates and drops its own `ain3005_test_<random>` database. It never uses
`MONGODB_DATABASE`. The test user needs create/drop permissions for these temporary databases.
No URI means skip; an explicitly configured unreachable server is a failure. A standalone skips only the
transaction test. TTL tests inspect configuration rather than waiting for background expiry.

## References

- [PyMongo connection guide](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/connect/)
- [PyMongo transactions and callback retries](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/crud/transactions/)
- [PyMongo async migration guide](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/reference/migration/)
- The accompanying lecture notes, especially the end-of-module practice problems on slide 178.
