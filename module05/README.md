# Module 05: Thread Programming

[Course overview](../README.md) · [Module 04](../module04/README.md) · [Module 07](../module07/README.md)

**Lecture notes:** [Thread Programming in Python](../lecture-notes/module05-thread.programming.pdf).
Slide numbers below refer to the numbered slides, not PDF pages (two slides per page).

Read each exercise, predict its output, run it, then try the suggested change. All scripts are importable without
starting workers, making requests, or prompting for input. Both file paths and `python -m module05.exercise01`
work; file resources are resolved relative to the module.

## Setup and first run

Use Python 3.14+ and run these commands from the repository root:

```bash
uv sync
uv run python module05/exercise01.py
uv run python module05/exercise03.py
uv run python module05/exercise04.py
```

With pip, activate your virtual environment and install `python -m pip install -r module05/requirements.txt`.
Only the HTTP examples require a third-party library (`httpx`).

The original exercise numbers remain. Exercises 01-04 teach thread lifecycle and shared state; 05-09 compare ways
to perform I/O; 10 supplies the CPU workload reused by 19. Exercises 11-20 cover the rest of the lecture.
Exercise 08 now uses native async HTTP rather than `grequests` and gevent.

## Exercise map

| Exercise | Lecture slides | Observe | Try it |
|---|---|---|---|
| [01](exercise01.py) | 17-20 | Named thread, `start`, `join`, `is_alive`, result via `SimpleQueue`; result is 100000. | Try starting the same thread twice and explain the error. |
| [02](exercise02.py) | 9-14, 27-28 | Unprotected `+=`; observed count may still equal 80000. | Repeat on a free-threaded build. Does a correct run prove safety? |
| [03](exercise03.py) | 27-28 | Barriers force four workers to read the same value. Expected 400 increments, observed 100. | Draw one read/write round with two workers. |
| [04](exercise04.py) | 29-30 | A lock protects the complete increment; result is always 80000. | Move the read outside the lock and explain the race. |
| [05](exercise05.py) | 59, 62 | Save six sample symbols, or explicitly refresh the live list. | Use `--output` to choose another file. |
| [06](exercise06.py) | 9, 59, 65 | Sequential blocking I/O baseline. | Compare six calls against `--limit 1`. |
| [07](exercise07.py) | 69, 73-74 | `gather` + `to_thread` offloads a blocking function; a semaphore bounds concurrency. | Why would calling the function directly inside `async def` block? |
| [08](exercise08.py) | 67-72 | `AsyncClient` + `TaskGroup`: native awaitable HTTP; results retain input order. | Force one request to fail and inspect the exception group. |
| [09](exercise09.py) | 52-55 | A small thread pool uses `as_completed`; each future can succeed or fail independently. | Compare completion order with `executor.map` input order. |
| [10](exercise10.py) | 9-12, 58-59 | Count numbers divisible by 3 XOR 5; validate against an arithmetic formula. | Run with `15`: 6 good numbers, ratio 0.4. |
| [11](exercise11.py) | 31 | Nested inventory methods acquire an `RLock`; apple=30, pear=20. | Explain why replacing it with `Lock` would hang. |
| [12](exercise12.py) | 32-38 | Atomic balance checks and globally ordered locks; A=950, B=1050, total=2000. | Try insufficient funds and opposing transfers. |
| [13](exercise13.py) | 40-42 | Eight pool threads share three resource permits; peak use never exceeds three. | Set capacity to one, then two. |
| [14](exercise14.py) | 21-22, 43 | A `Thread` subclass stops through an `Event`, then is joined. | Set a long interval; stopping still wakes it immediately. |
| [15](exercise15.py) | 44, 80 | A bounded buffer uses condition predicates, two producers, two consumers, and close/drain semantics. | Reduce capacity to one; every integer 0..9 must still appear once. |
| [16](exercise16.py) | 45-46 | A reusable barrier separates load, process, and save phases. | Change load delays; phase order must remain intact. |
| [17](exercise17.py) | 47-48 | Bounded queue, backpressure, failure reporting, sentinels, `task_done`, and `join`. | Add a negative item; it fails without preventing shutdown. |
| [18](exercise18.py) | 55 | Cancel a queued future; a running future cannot be cancelled this way. `result()` re-raises errors. | Why is an Event still needed for the running task? |
| [19](exercise19.py) | 56-61 | Same CPU calculation sequentially, in threads, and in spawned processes. | Increase `--n` until process startup is a smaller share of runtime. |
| [20](exercise20.py) | 71-75, 80 | Bounded async checks, per-request deadlines, handled failures, and fail-fast sibling cancellation. | Move the timeout outside the semaphore; explain the changed deadline. |

## Compare the I/O examples

```bash
uv run python module05/exercise05.py
uv run python module05/exercise06.py
uv run python module05/exercise07.py --workers 3
uv run python module05/exercise08.py --workers 3
uv run python module05/exercise09.py --workers 3
```

These commands work offline. [resources/tickers.json](resources/tickers.json) contains **fictional** prices and each
fetch simulates 50 ms of waiting. All four approaches return the same symbol/price pairs; exercise 09 may return
them in a different order. Roughly 0.3 seconds sequentially versus two waiting batches with three workers is a
useful prediction, not a performance assertion. Startup, scheduling, and client construction also cost time.

To contact the public service explicitly:

```bash
uv run python module05/exercise08.py --live --limit 3 --workers 2
uv run python module05/exercise05.py --live
```

Requests have a five-second HTTP timeout and check status codes and response shape. Access restrictions, invalid
symbols, or rate limits can still produce errors. There are no automatic retries. `--limit` is bounded to six sample
symbols and `--workers` to sixteen. A worker limit bounds simultaneous requests, not requests per second.

Exercise 05 writes to ignored `module05/output/symbols.json`. The original large
[resources/symbols.json](resources/symbols.json) is retained as a historical snapshot; the runnable comparisons
use the six curated symbols so they do not depend on old listings or accidentally request thousands of tickers.

## Concurrency lessons to check

- A correct output from exercise 02 is an observation, not a synchronization guarantee. Exercise 03 exposes a
  controlled bad interleaving without depending on lucky scheduling.
- Keep the check and the update inside one critical section. In exercise 12, lock order uses object identity,
  which is unique and stable while these account objects exist. Self-transfers are rejected before acquiring locks.
- An `RLock` permits re-entry by one thread; it does not solve cycles between different threads.
- Conditions wait for **state**, not for a notification to be remembered. `wait_for` rechecks its predicate while
  holding the condition lock. Closing the buffer wakes both producers and consumers.
- A queue's `join()` counts unfinished tasks; a thread's `join()` waits for a worker to exit. The queue example
  needs both, and calls `task_done()` for failures and stop sentinels too.
- Cancelling an asyncio task that awaits `to_thread` does not forcibly stop its underlying thread.
  Blocking operations still need their own timeout or cooperative shutdown mechanism.
- A `TaskGroup` waits for its children and cancels siblings on an unhandled failure. Exercise 20 contrasts
  converting known errors into results with letting an error escape.

On GIL-enabled CPython, threads can overlap I/O waits, while pure Python CPU work generally benefits from
processes. Optional free-threaded builds can behave differently; exercises 02 and 19 print
`sys._is_gil_enabled()`. Never use elapsed-time thresholds as correctness tests.

```bash
uv run python module05/exercise19.py --n 2000000 --workers 2
```

Process startup is included in the measurement. The worker function is at module scope, its data is picklable,
and process creation stays under the main guard. The explicit `spawn` context also exercises the Windows path.
For this particular problem the constant-time arithmetic formula beats all three loops; a better algorithm can
matter more than concurrency.

## Further practice

1. **Parallel word count** (slide 80): create eight text files, count words with a thread pool and a process pool,
   preserve filename/result association, and explain whether reading or counting dominates.
2. **Dining philosophers** (slide 80): use five locks, impose one global acquisition order, and run a finite number
   of meals. Check completion and total meals; avoid leaving an intentional deadlock running.
3. **Async link checker** (slide 80): extend exercise 20 to twenty simulated links, five active checks, and one-second
   deadlines. Record peak concurrency and collect both successes and failures.
4. **Diagnose a broken consumer**: remove `task_done()` in a copy of exercise 17. Run that copy with an external
   timeout, then explain why the queue's unfinished-task counter never reaches zero.

## Tests

```bash
uv run pytest module05/tests -q
```

Tests check forced lost updates, invariant preservation, atomic withdrawals, ordered transfers, bounded resource
use, buffer shutdown, queue draining, CPU partitioning, async cancellation, and HTTP failures.
HTTP uses `httpx.MockTransport`; no public API is contacted. Tests assert outcomes and synchronization properties,
not a particular interleaving or benchmark speedup.

For a pip-only setup, install `pytest` in addition to this module's requirements before running these tests.

## References

- [Python 3.14 threading](https://docs.python.org/3.14/library/threading.html)
- [Python free-threading guide](https://docs.python.org/3.14/howto/free-threading-python.html)
- The accompanying lecture notes, particularly the practice problems on slide 80.
