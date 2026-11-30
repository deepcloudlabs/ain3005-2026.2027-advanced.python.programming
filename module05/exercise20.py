"""Bound async checks with a semaphore, TaskGroup, and per-request timeouts."""

import asyncio


async def check_link(name: str, delay: float) -> str:
    await asyncio.sleep(delay)
    if name == "broken":
        raise LookupError("simulated missing page")
    return "200 OK"


async def check_links(
    links: list[tuple[str, float]], *, workers: int = 3, timeout: float = 0.1
) -> dict[str, str]:
    if workers < 1 or timeout <= 0:
        raise ValueError("workers and timeout must be positive")
    if len({name for name, _ in links}) != len(links):
        raise ValueError("link names must be unique")
    slots = asyncio.Semaphore(workers)

    async def check(name: str, delay: float) -> str:
        async with slots:
            try:
                # The deadline starts AFTER admission, not while queued.
                async with asyncio.timeout(timeout):
                    return await check_link(name, delay)
            except TimeoutError:
                return "timeout"
            except LookupError as exc:
                return str(exc)
            # Do not swallow CancelledError: TaskGroup needs cancellation.

    async with asyncio.TaskGroup() as group:
        tasks = {name: group.create_task(check(name, delay)) for name, delay in links}
    return {name: task.result() for name, task in tasks.items()}


async def fail_fast_demo() -> bool:
    """An unhandled failure cancels siblings; cleanup still runs."""
    cleaned_up = asyncio.Event()

    async def slow() -> None:
        try:
            await asyncio.sleep(10)
        finally:
            cleaned_up.set()

    try:
        async with asyncio.TaskGroup() as group:
            slow_task = group.create_task(slow())
            group.create_task(check_link("broken", 0.01))
    except* LookupError as errors:
        print(f"TaskGroup raised {len(errors.exceptions)} LookupError")
    return slow_task.cancelled() and cleaned_up.is_set()


async def main() -> None:
    results = await check_links([("fast", 0.01), ("slow", 0.3), ("broken", 0.02)])
    print(results)
    print(f"Fail-fast sibling cancelled and cleaned up: {await fail_fast_demo()}")


if __name__ == "__main__":
    asyncio.run(main())
