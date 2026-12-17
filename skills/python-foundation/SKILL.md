---
name: python-foundation
description: Teach and apply Python fundamentals (curriculum Level 1) — environment setup with venv/uv, variables and types, operators, control flow and match, strings, lists/tuples/sets/dicts, functions and arguments, lambda, recursion, comprehensions, classes and inheritance, exceptions, modules and packages, files with pathlib, JSON and CSV, pip and pyproject.toml, type hints, dataclasses and enums. Use when someone is learning Python, coming from JavaScript/TypeScript, or asks how a basic Python construct works.
---

# Python Foundation

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Give a learner a correct mental model of Python's core language so later levels (backend, data, ML) build on solid ground. Python looks simple, but its semantics (references, mutability, truthiness, scoping) differ from JavaScript in ways that cause real bugs.

## Scope

**In scope:** Level 1 topics in `context/learning-path.md`.

**Out of scope:** generators, decorators, async and concurrency (`python-advanced`); project structure and packaging for teams (`python-project-architecture`); pytest in depth (`python-testing`); web services (`python-backend`).

## When to Use

- A learner starts Python or takes the Level 1 diagnostic.
- Questions like "what does `*args` mean", "why did my list change", "difference between tuple and list".
- A JavaScript/TypeScript developer needs the Python equivalent of a construct.

## Prerequisites

None. Comfort with a terminal helps.

## Learning Objectives

After this skill the learner can:
1. Create a virtual environment and a `pyproject.toml`, and install pinned dependencies.
2. Predict the behavior of code involving mutable and immutable objects, references and default arguments.
3. Choose the right built-in collection and use comprehensions idiomatically.
4. Write functions with positional, keyword, default, `*args` and `**kwargs` parameters, with type hints.
5. Model data with classes, dataclasses and enums; use inheritance and `super()` correctly.
6. Handle errors with specific exceptions and clean up with `with`.
7. Read and write text, JSON and CSV files safely.

## Core Concepts

**Everything is an object; names are references.** `a = [1, 2]; b = a` makes two names for one list. `b.append(3)` changes what `a` sees. Assignment never copies. Use `list(a)`, `a.copy()` or `copy.deepcopy(a)` to copy. JavaScript arrays behave the same; the difference is that Python has more immutable types (`int`, `str`, `tuple`, `frozenset`) and uses them as dict keys.

**Mutability.** Lists, dicts, sets and most objects are mutable; numbers, strings, tuples and frozensets are not. Only hashable (normally immutable) values can be dict keys or set members.

**Truthiness.** `0`, `0.0`, `""`, `[]`, `{}`, `set()`, `None` and `False` are falsy. Unlike JavaScript, an empty list is falsy, and there is no `undefined`. Test `if x is None` when you mean "missing", not `if not x`.

**Equality and identity.** `==` compares values (`__eq__`), `is` compares identity. Use `is` only with singletons (`None`, `True`, `False`).

**Numbers.** `int` has arbitrary precision. `/` always returns `float`, `//` is floor division, `%` follows the sign of the divisor. Floats are IEEE 754: `0.1 + 0.2 != 0.3`; use `decimal.Decimal` or integer minor units for money.

**Scope (LEGB).** Local, Enclosing, Global, Built-in. Blocks (`if`, `for`) do not create scope: a loop variable survives the loop. Assigning to a name makes it local unless declared `global`/`nonlocal`.

**Functions are objects.** They can be passed, returned and stored. Default argument values are evaluated **once**, at definition time — the source of the mutable-default bug.

**Iteration protocol.** `for x in obj` calls `iter(obj)` then `next()` until `StopIteration`. Lists, dicts (keys), strings, files and generators are iterable. `enumerate` and `zip` produce pairs without index arithmetic.

**Classes.** `__init__` initializes an instance; methods receive `self` explicitly. Class attributes are shared across instances; instance attributes live on `self`. Dunder methods (`__repr__`, `__eq__`, `__len__`, `__iter__`) integrate with built-ins. `super().__init__(...)` calls the next class in the method resolution order.

**Exceptions** are the normal error channel (no error-return convention). `try/except/else/finally`: `else` runs if no exception, `finally` always runs.

**Modules and packages.** A `.py` file is a module; a directory of modules (usually with `__init__.py`) is a package. `if __name__ == "__main__":` guards code that should run only when the file is executed directly.

**Type hints** are annotations checked by tools (mypy, Pyright), not at runtime (`rules/type-safety.md`).

## Implementation

Environment:

```bash
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
# or, with uv:
uv init expense-tracker && cd expense-tracker && uv add rich && uv run python -V
```

Simple example — the mutable default bug and its fix:

```python
def add_item_bad(item: str, items: list[str] = []) -> list[str]:  # one shared list!
    items.append(item)
    return items

def add_item(item: str, items: list[str] | None = None) -> list[str]:
    if items is None:
        items = []
    items.append(item)
    return items

print(add_item_bad("a"), add_item_bad("b"))  # ['a', 'b'] ['a', 'b']
print(add_item("a"), add_item("b"))          # ['a'] ['b']
```

Collections and comprehensions:

```python
from collections import Counter

words = "the cat and the hat".split()
counts = Counter(words)                              # Counter({'the': 2, ...})
lengths = {w: len(w) for w in set(words)}            # dict comprehension
long_words = [w.upper() for w in words if len(w) > 2]
pairs = list(zip(words, range(len(words))))
for index, word in enumerate(words, start=1):
    print(f"{index:>2}. {word}")
```

Real-world example — a typed domain model with file persistence:

```python
from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from pathlib import Path


class Category(Enum):
    FOOD = "food"
    TRAVEL = "travel"
    OTHER = "other"


class ExpenseError(Exception):
    """Base error for the expense tracker."""


@dataclass(frozen=True)
class Expense:
    amount: Decimal
    category: Category
    spent_on: date
    note: str = ""

    def __post_init__(self) -> None:
        if self.amount <= 0:
            raise ExpenseError(f"amount must be positive, got {self.amount}")


@dataclass
class Ledger:
    expenses: list[Expense] = field(default_factory=list)

    def add(self, expense: Expense) -> None:
        self.expenses.append(expense)

    def total_by_category(self) -> dict[Category, Decimal]:
        totals: dict[Category, Decimal] = {}
        for e in self.expenses:
            totals[e.category] = totals.get(e.category, Decimal("0")) + e.amount
        return totals

    def save_json(self, path: Path) -> None:
        rows = [{**asdict(e), "amount": str(e.amount), "category": e.category.value,
                 "spent_on": e.spent_on.isoformat()} for e in self.expenses]
        path.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    @classmethod
    def load_json(cls, path: Path) -> Ledger:
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return cls()
        except json.JSONDecodeError as exc:
            raise ExpenseError(f"corrupted ledger file: {path}") from exc
        return cls([Expense(Decimal(r["amount"]), Category(r["category"]),
                            date.fromisoformat(r["spent_on"]), r.get("note", "")) for r in rows])

    def export_csv(self, path: Path) -> None:
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["amount", "category", "spent_on", "note"])
            for e in self.expenses:
                writer.writerow([e.amount, e.category.value, e.spent_on.isoformat(), e.note])
```

`match` (3.10+) for structured branching:

```python
def describe(command: list[str]) -> str:
    match command:
        case ["add", amount, category]:
            return f"add {amount} to {category}"
        case ["list"]:
            return "list all"
        case _:
            return "unknown command"
```

## Advanced Topics

- **Unpacking:** `first, *rest = items`; `{**defaults, **overrides}`; keyword-only parameters after `*`, positional-only before `/`.
- **`__slots__`** to reduce per-instance memory for many small objects.
- **`functools.total_ordering`, `@property`, `@classmethod`, `@staticmethod`.**
- **`enum.StrEnum` / `IntEnum`** when values must behave like `str`/`int`.
- **Dataclass options:** `frozen=True`, `slots=True`, `kw_only=True`, `order=True`.
- **Recursion limits:** CPython limits recursion depth (see `sys.getrecursionlimit()`); prefer iteration for deep structures — Python has no tail-call optimization.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Mutable default argument (`def f(x=[])`) | Default to `None`; create inside (`rules/python-coding-standards.md` PY-40) |
| `if not value:` when `0` or `""` is valid | `if value is None:` |
| Modifying a list while iterating over it | Iterate over a copy or build a new list with a comprehension |
| Using `float` for money | `Decimal` or integer minor units |
| Bare `except:` hiding bugs | Catch specific exceptions (PY-20) |
| `open()` without `with` or encoding | `with path.open(encoding="utf-8") as fh:` |
| Shadowing built-ins (`list = ...`, `id = ...`) | Use descriptive names |
| Expecting `copy()` to copy nested lists | `copy.deepcopy` |
| Installing packages globally | Always use a virtual environment |
| Late binding in closures inside loops (`lambda: i`) | Bind the value: `lambda i=i: i` or use `functools.partial` |

## Best Practices

- Follow PEP 8 via Ruff (`rules/python-coding-standards.md` PY-60); type-hint public functions (`rules/type-safety.md` TS-01).
- Prefer `pathlib.Path` to string paths, f-strings to `%`/`format`, comprehensions to `map`/`filter` with lambdas.
- Model data with dataclasses or enums rather than loose dicts and magic strings.
- Keep functions small and pure where possible; isolate I/O.
- Use `logging`, not `print`, once code becomes a program (PY-30).

## Performance

- Membership tests: `set`/`dict` are O(1) average; `list` is O(n).
- Build strings with `"".join(parts)`, not `+=` in loops.
- Comprehensions are faster and clearer than appending in loops for simple transforms.
- Measure with `timeit` before optimizing (`rules/performance.md` PE-01).

## Security

- Never `eval` or `exec` user input (`rules/security.md` SE-03); parse with `int()`, `json.loads`, or `ast.literal_eval` for literals.
- Never hard-code credentials; read them from environment variables (SE-20).
- Validate file paths from users stay inside an allowed directory (SE-05).
- Install packages only from trusted indexes and check names for typos (SE-41).

## Testing

- Start with `pytest`: a `test_ledger.py` file in your project's tests folder with plain `assert` statements.
- Test edge cases: empty input, invalid amounts, unknown categories, corrupted files (use `tmp_path`).
- Use `pytest.raises(ExpenseError)` for error paths.
- Details: `python-testing`.

## Production

- Pin dependencies in a lock file (PY-50), declare `requires-python` (PY-03).
- Use a `src/` layout once code is shared (PY-10).
- Return non-zero exit codes from CLIs on failure; print user-facing errors to stderr.

## Exercises

1. **(Beginner)** Write `fizzbuzz(n: int) -> list[str]` and tests for 1, 3, 5, 15 and 0.
2. **(Beginner)** Predict the output, then run: `a = [[0] * 3] * 3; a[0][0] = 1; print(a)`. Explain the result and fix it.
3. **(Intermediate)** Implement `group_by(items, key)` returning `dict[K, list[T]]` with type hints, and a comprehension-based version.
4. **(Intermediate)** Write a `Temperature` class with `__eq__`, `__lt__`, `__repr__`, and conversions; use `functools.total_ordering`.
5. **(Advanced)** Write a recursive and an iterative directory size calculator with `pathlib`; compare on a deep tree and explain the recursion limit.

## Mini Projects

**CLI expense tracker** — full specification and acceptance criteria in `context/projects/beginner.md` (B1). Uses dataclasses, enums, JSON/CSV, exceptions, argparse and pytest.

## Official Documentation

- Python tutorial: https://docs.python.org/3/tutorial/index.html
- Data model: https://docs.python.org/3/reference/datamodel.html
- dataclasses: https://docs.python.org/3/library/dataclasses.html · enum: https://docs.python.org/3/library/enum.html
- json: https://docs.python.org/3/library/json.html · csv: https://docs.python.org/3/library/csv.html · pathlib: https://docs.python.org/3/library/pathlib.html
- venv: https://docs.python.org/3/library/venv.html · uv: https://docs.astral.sh/uv/ · Packaging guide: https://packaging.python.org/
- typing: https://docs.python.org/3/library/typing.html · PEP 8: https://peps.python.org/pep-0008/

Last verified: Python docs root verified 2026-12-17 (3.15 stable); other links listed in `context/official-documentation.md`.

## Related Skills

- `python-advanced` — generators, decorators, concurrency and internals.
- `python-testing` — pytest in depth.
- `python-project-architecture` — layout, packaging, tooling for real projects.
- `numpy` and `pandas` — the next step toward data science.
