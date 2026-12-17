---
name: python-advanced
description: Advanced Python (curriculum Level 2) — iterators and generators, decorators, context managers, closures, descriptors, metaclasses, memory management and garbage collection, the GIL and free-threaded builds, threading, multiprocessing, concurrent.futures, asyncio with TaskGroup, timeouts and cancellation, CPython internals, and advanced typing (generics, Protocol, ParamSpec, overloads). Use when writing reusable abstractions, choosing a concurrency model, debugging async code, or explaining how Python works internally.
---

# Advanced Python

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Master the language features that libraries are built from, and choose concurrency correctly. Most production Python bugs above beginner level are concurrency, resource-lifetime and abstraction bugs covered here.

## Scope

**In scope:** language internals and abstractions, concurrency primitives and models, advanced typing.

**Out of scope:** profiling and optimization method (`python-performance`); test techniques (`python-testing`); FastAPI specifics (`python-backend`).

## When to Use

- Writing decorators, context managers, generators or descriptor-based APIs.
- Choosing between asyncio, threads and processes, or debugging hangs, races or "coroutine was never awaited".
- Explaining memory growth, reference cycles, or the GIL.
- Typing generic or higher-order code.

## Prerequisites

`python-foundation` (Level 1 complete).

## Learning Objectives

1. Implement lazy pipelines with generators and explain when a generator's `finally` runs.
2. Write parameterized decorators that preserve signatures and types.
3. Manage resources with class-based and `contextlib` context managers, sync and async.
4. Explain reference counting, the cyclic GC and why `__del__` is unreliable.
5. Pick a concurrency model for a workload and justify it with measurements.
6. Write structured async code with `TaskGroup`, timeouts and cancellation.
7. Type decorators and generic containers with `ParamSpec`, `TypeVar` and `Protocol`.

## Core Concepts

**Generators** are functions with `yield`; calling one returns an iterator whose frame is suspended between `next()` calls. They give constant-memory streaming. `yield from` delegates to a sub-iterator. A generator's `finally` runs when it is exhausted, closed (`close()`), or garbage-collected — so close generators that hold resources, or wrap them in a context manager.

**Closures** capture variables (cells), not values; `nonlocal` rebinds an enclosing variable.

**Decorators** are callables that take a function and return a replacement: `@d def f` means `f = d(f)`. Use `functools.wraps` to keep `__name__`, `__doc__` and `__wrapped__`.

**Context managers** implement `__enter__`/`__exit__` (or `__aenter__`/`__aexit__`); `__exit__` receives the exception and can suppress it by returning `True` (rarely correct). `contextlib.contextmanager` turns a generator into one; `ExitStack` manages a dynamic number of resources.

**Descriptors** are objects with `__get__`/`__set__`/`__delete__` stored on a class; `property`, methods, `classmethod` and `staticmethod` are all descriptors. Attribute lookup checks data descriptors on the type before the instance `__dict__`.

**Metaclasses** create classes. `__init_subclass__` and class decorators cover most needs (plugin registration, validation) more simply; reach for a metaclass only when you must control class creation itself.

**Memory.** CPython frees an object when its reference count hits zero; a cyclic garbage collector finds unreachable cycles. Large memory growth usually means objects are still referenced (caches, globals, closures, exception tracebacks), not a "leak" in CPython.

**The GIL.** On the default CPython build, one thread executes Python bytecode at a time. Threads still help for blocking I/O and for C extensions that release the GIL (NumPy, many I/O libraries). CPU-bound pure Python needs processes or native code. CPython 3.13 introduced an optional free-threaded build, and 3.14 made it officially supported (still optional); use it only after confirming every dependency supports it.

**asyncio** runs coroutines cooperatively on one thread: a coroutine yields control only at `await`. Blocking calls (`time.sleep`, `requests`, heavy CPU) freeze every task. Structured concurrency with `asyncio.TaskGroup` (3.11+) cancels siblings when one fails and raises an `ExceptionGroup`; `asyncio.timeout()` bounds waits.

| Workload | Model |
|---|---|
| Many concurrent network waits with async libraries | asyncio |
| Blocking I/O libraries, modest concurrency | `ThreadPoolExecutor` |
| CPU-bound Python | `ProcessPoolExecutor` / multiprocessing, or vectorize |
| CPU-bound NumPy/PyTorch | Often threads are fine (GIL released); measure |

## Implementation

Simple example — generator pipeline over a large file:

```python
from collections.abc import Iterable, Iterator
from pathlib import Path


def read_lines(path: Path) -> Iterator[str]:
    with path.open(encoding="utf-8") as fh:
        yield from fh


def errors_only(lines: Iterable[str]) -> Iterator[str]:
    return (line for line in lines if " ERROR " in line)


def count_errors(path: Path) -> int:
    return sum(1 for _ in errors_only(read_lines(path)))
```

Typed, parameterized retry decorator:

```python
import functools
import logging
import random
import time
from collections.abc import Callable
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")
logger = logging.getLogger(__name__)


def retry(
    *, attempts: int = 3, base_delay: float = 0.2,
    retry_on: tuple[type[BaseException], ...] = (ConnectionError, TimeoutError),
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    if attempts < 1:
        raise ValueError("attempts must be >= 1")

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            for attempt in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except retry_on as exc:
                    if attempt == attempts:
                        raise
                    delay = base_delay * 2 ** (attempt - 1) * (1 + random.random())
                    logger.warning("retry %d/%d after %s: %.2fs", attempt, attempts, type(exc).__name__, delay)
                    sleep(delay)
            raise AssertionError("unreachable")
        return wrapper
    return decorator
```

Real-world example — bounded concurrent HTTP checks with asyncio (uses `httpx`):

```python
import asyncio

import httpx


async def check(client: httpx.AsyncClient, url: str, sem: asyncio.Semaphore) -> tuple[str, int | str]:
    async with sem:
        try:
            async with asyncio.timeout(5):
                response = await client.get(url)
            return url, response.status_code
        except (httpx.HTTPError, TimeoutError) as exc:
            return url, type(exc).__name__


async def check_all(urls: list[str], limit: int = 20) -> list[tuple[str, int | str]]:
    sem = asyncio.Semaphore(limit)
    async with httpx.AsyncClient(follow_redirects=True) as client:
        async with asyncio.TaskGroup() as tg:
            tasks = [tg.create_task(check(client, u, sem)) for u in urls]
    return [t.result() for t in tasks]


if __name__ == "__main__":
    print(asyncio.run(check_all(["https://example.com"])))
```

Calling blocking or CPU-bound code from async code:

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

def cpu_heavy(n: int) -> int:
    return sum(i * i for i in range(n))

async def main() -> None:
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor() as pool:
        total = await loop.run_in_executor(pool, cpu_heavy, 10_000_000)
    text = await asyncio.to_thread(Path("data.txt").read_text, encoding="utf-8")  # blocking I/O off the loop
    print(total, len(text))
```

Context manager with `contextlib`:

```python
import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager

logger = logging.getLogger(__name__)

@contextmanager
def timed(label: str) -> Iterator[None]:
    start = time.perf_counter()
    try:
        yield
    finally:
        logger.info("%s took %.3fs", label, time.perf_counter() - start)
```

## Advanced Topics

- **`__init_subclass__` plugin registry** instead of a metaclass.
- **Descriptors for validated attributes** (`__set_name__` gives the attribute name).
- **`weakref`** for caches that must not keep objects alive.
- **`dis.dis(func)`** to read bytecode; `sys.getrefcount`, `gc.get_referrers` for debugging references; `tracemalloc` snapshots for growth.
- **`contextvars`** for per-task context (request IDs) in async code.
- **Typing:** `Protocol` (structural), `TypeVar` bounds/constraints, PEP 695 syntax on 3.12+, `@overload`, `TypeGuard`/`TypeIs`, `Self`, `Concatenate`.
- **Free-threaded CPython and subinterpreters** (`concurrent.interpreters` in 3.14): promising for CPU parallelism, but verify library support first.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Calling `requests` or `time.sleep` inside `async def` | Use async libraries, `asyncio.to_thread`, or a sync endpoint (`rules/architecture.md` AR-21) |
| Forgetting `await` (coroutine never awaited) | Enable `PYTHONASYNCIODEBUG=1`; type checkers flag unused coroutines |
| Fire-and-forget `create_task` whose reference is dropped | Keep references or use `TaskGroup` |
| Catching `Exception` around `await` and swallowing `CancelledError` | `CancelledError` derives from `BaseException` (3.8+); re-raise it if caught |
| Threads for CPU-bound pure Python | Processes or vectorization (`rules/performance.md` PE-12) |
| Decorator without `functools.wraps` | Always wrap |
| Generator holding a file open forever | Consume fully, `close()`, or wrap in a context manager |
| Unbounded `gather` over 100k tasks | Semaphore or bounded worker pool |
| Shared mutable state across threads without locks | `threading.Lock`, queues, or avoid sharing |

## Best Practices

- Prefer composition and plain functions; use metaclasses and descriptors only when simpler tools fail.
- Use structured concurrency (`TaskGroup`) and explicit timeouts on every external wait (`rules/production-readiness.md` PR-12).
- Type public decorators with `ParamSpec` so call sites stay checked (`rules/type-safety.md`).
- Keep the event loop free of blocking work (AR-21).

## Performance

- Generators trade a little per-item overhead for constant memory; for small data, lists are faster.
- Thread and process pools have startup and serialization costs; size them from measurements.
- Process pools pickle arguments and results — send small inputs (paths, IDs), not large objects.
- Profile async code with a sampling profiler; `asyncio` debug mode logs slow callbacks.

## Security

- Do not pass untrusted data through `pickle`, which multiprocessing uses internally for arguments — only pass data you created (`rules/security.md` SE-10).
- Timeouts and concurrency limits prevent resource exhaustion from slow or malicious endpoints.
- Avoid dynamic attribute access (`getattr(obj, user_input)`) on untrusted names.

## Testing

- Decorators: test with a fake `sleep` (dependency injection) to avoid slow tests.
- Async: `pytest-asyncio` or `anyio`'s pytest plugin; test timeouts and cancellation paths.
- Concurrency: test invariants under many iterations; use `threading.Barrier` to force interleavings.
- Generators: test laziness (no work until iterated) and cleanup (`close()` triggers `finally`).

## Production

- Configure thread and process pool sizes explicitly; document why.
- Propagate correlation IDs with `contextvars`.
- Use graceful shutdown: cancel tasks, wait with a timeout, close clients (PR-11).

## Exercises

1. **(Beginner)** Write a generator `chunked(iterable, size)` and tests for exact, partial and empty input.
2. **(Intermediate)** Write a `@timed` decorator that logs duration and works on both sync and async functions.
3. **(Intermediate)** Implement a `Positive` descriptor that validates numeric attributes and uses `__set_name__`.
4. **(Advanced)** Fetch 200 URLs with threads, asyncio and processes; measure, plot timings, and explain the results in terms of the GIL and I/O waiting.
5. **(Advanced)** Find and fix a memory growth bug caused by an unbounded module-level cache; prove it with `tracemalloc`.

## Mini Projects

**File processing utility** (`context/projects/beginner.md`, B3): plugin registry via `__init_subclass__` or a decorator, generator pipeline, per-plugin thread/process pool choice with measurements.

## Official Documentation

- itertools: https://docs.python.org/3/library/itertools.html · functools: https://docs.python.org/3/library/functools.html · contextlib: https://docs.python.org/3/library/contextlib.html
- Descriptor HOWTO: https://docs.python.org/3/howto/descriptor.html · Data model: https://docs.python.org/3/reference/datamodel.html
- asyncio: https://docs.python.org/3/library/asyncio.html · threading: https://docs.python.org/3/library/threading.html · multiprocessing: https://docs.python.org/3/library/multiprocessing.html · concurrent.futures: https://docs.python.org/3/library/concurrent.futures.html
- gc: https://docs.python.org/3/library/gc.html · tracemalloc: https://docs.python.org/3/library/tracemalloc.html · Free-threading HOWTO: https://docs.python.org/3/howto/free-threading-python.html
- typing: https://docs.python.org/3/library/typing.html · PEP 695: https://peps.python.org/pep-0695/ · HTTPX: https://www.python-httpx.org/

Last verified: Python docs root 2026-12-17; the rest are listed in `context/official-documentation.md` (run `scripts/check_doc_links.py`).

## Related Skills

- `python-foundation` — prerequisites.
- `python-performance` — measuring and optimizing what you build here.
- `python-testing` — testing async and concurrent code.
- `python-backend` — async in FastAPI and SQLAlchemy.
