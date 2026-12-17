---
name: python-testing
description: Test Python code with pytest — fixtures, parametrization, tmp_path and monkeypatch, unittest.mock and fakes, async tests, property-based testing with Hypothesis, coverage.py branch coverage, testing FastAPI with dependency overrides, database integration tests, and ML/data tests (pipeline smoke tests, deterministic seeds, float tolerances, behavioral model tests). Use when writing or reviewing tests, designing a test strategy, or making flaky or slow tests reliable.
---

# Python Testing

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Write tests that catch regressions in behavior, run fast and deterministically, and give confidence to change code — for ordinary Python, APIs, data code and models.

## Scope

**In scope:** pytest techniques, test design, mocking strategy, coverage, API/database/async tests, ML and data tests.

**Out of scope:** model evaluation methodology (`model-evaluation`); LLM evaluation datasets (`llm-engineering`, `rag-development`); load testing (`python-performance`, `model-deployment`).

## When to Use

- Adding tests for new code or a bug fix.
- Tests that are flaky, slow, or only assert that mocks were called.
- Deciding what to unit-test vs integration-test.

## Prerequisites

`python-foundation`; `python-project-architecture` for dependency injection.

## Learning Objectives

1. Write focused pytest tests with fixtures and parametrization.
2. Choose between fakes, mocks and real dependencies at each boundary.
3. Test error paths, boundaries and async code.
4. Use Hypothesis to test invariants.
5. Measure branch coverage and interpret it.
6. Test data transformations and ML pipelines deterministically.

## Core Concepts

**Test behavior through public interfaces** (`rules/testing.md` TE-02). A test should fail when behavior breaks and survive refactoring.

**Arrange–Act–Assert**, one behavior per test, a descriptive name (`test_pay_rejects_already_paid_invoice`).

**Fixtures** provide setup with explicit scope (`function`, `module`, `session`); `yield` fixtures clean up. Built-ins: `tmp_path`, `monkeypatch`, `capsys`, `caplog`.

**Test doubles.** A *fake* is a working lightweight implementation (in-memory repository); a *stub* returns canned values; a *mock* records calls. Prefer fakes for your own interfaces; mock only external boundaries; use `autospec=True` so mocks fail on wrong signatures.

**Parametrization** turns tables of cases into tests (`@pytest.mark.parametrize`).

**Property-based testing** generates inputs to check invariants (round-trips, idempotence, ordering), finding edge cases you did not think of.

**Coverage** shows untested lines and branches; 100% coverage does not mean correct behavior (TE-08).

**Determinism**: seed randomness, freeze or inject time, avoid network, isolate filesystem with `tmp_path`, compare floats with tolerances (TE-32).

## Implementation

Fixtures, parametrization and error paths:

```python
import pytest

from expenses.parsing import ParseError, parse_amount


@pytest.mark.parametrize(
    ("raw", "expected_paise"),
    [("10", 1000), ("10.5", 1050), ("0.01", 1), ("1,234.50", 123450)],
)
def test_parse_amount_valid(raw: str, expected_paise: int) -> None:
    assert parse_amount(raw) == expected_paise


@pytest.mark.parametrize("raw", ["", "abc", "-5", "1.234", "1e3"])
def test_parse_amount_rejects_invalid(raw: str) -> None:
    with pytest.raises(ParseError):
        parse_amount(raw)
```

Files and environment:

```python
from pathlib import Path

def test_load_missing_file_returns_empty(tmp_path: Path) -> None:
    assert Ledger.load_json(tmp_path / "missing.json").expenses == []

def test_settings_reads_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BILLING_DATABASE_URL", "sqlite://")
    monkeypatch.setenv("BILLING_PAYMENTS_API_KEY", "test-key")
    assert Settings().database_url == "sqlite://"
```

Mocking an external boundary with `autospec`:

```python
from unittest.mock import create_autospec

def test_pay_propagates_gateway_timeout() -> None:
    gateway = create_autospec(PaymentGateway, instance=True)
    gateway.charge.side_effect = TimeoutError
    repo = FakeRepo(Invoice("i1", "c1", Decimal("5")))
    with pytest.raises(TimeoutError):
        InvoicingService(repo, gateway).pay("i1")
    assert repo.items["i1"].paid is False   # no partial write
```

Hypothesis round-trip property:

```python
from hypothesis import given, strategies as st

@given(st.lists(st.integers(min_value=1, max_value=10**9)))
def test_json_round_trip_preserves_amounts(amounts: list[int]) -> None:
    assert decode(encode(amounts)) == amounts
```

FastAPI with dependency overrides (TE-21):

```python
from fastapi.testclient import TestClient

from app.main import create_app
from app.api.deps import get_current_user, get_notes_repo


def test_cannot_read_another_users_note() -> None:
    app = create_app()
    app.dependency_overrides[get_current_user] = lambda: User(id="u1")
    app.dependency_overrides[get_notes_repo] = lambda: FakeNotesRepo({"n1": Note(id="n1", owner_id="u2")})
    response = TestClient(app).get("/notes/n1")
    assert response.status_code == 404
```

ML pipeline smoke test and determinism (TE-31, TE-32):

```python
import numpy as np
import pandas as pd

def test_pipeline_fits_and_predicts_on_tiny_data() -> None:
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"age": rng.integers(18, 80, 40), "plan": rng.choice(["a", "b", None], 40),
                       "churned": rng.integers(0, 2, 40)})
    model = build_pipeline(random_state=0).fit(df[["age", "plan"]], df["churned"])
    proba = model.predict_proba(df[["age", "plan"]])[:, 1]
    assert proba.shape == (40,) and np.all((proba >= 0) & (proba <= 1))

def test_pipeline_handles_unseen_category() -> None:
    model = build_pipeline(random_state=0).fit(train_X, train_y)
    model.predict(pd.DataFrame({"age": [30], "plan": ["never-seen"]}))   # must not raise
```

## Advanced Topics

- **Async tests** with `pytest-asyncio` (or AnyIO's plugin); test timeouts and cancellation.
- **Integration tests with containers** (for example Testcontainers) for PostgreSQL/Redis (TE-07); mark with `@pytest.mark.integration`.
- **Snapshot tests** only for stable, reviewed outputs (rendered reports), never for business logic.
- **Mutation testing** (mutmut, cosmic-ray) to measure test strength on critical modules.
- **Behavioral model tests** (TE-33): invariance, directional expectation and minimum functionality suites.
- **Test data builders/factories** for complex objects.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Asserting only `mock.assert_called_once()` | Assert outcomes and state (TE-02) |
| Mocking your own classes everywhere | Use fakes or real objects; mock I/O boundaries |
| `patch("module.thing")` at the wrong import path | Patch where it is looked up, or inject the dependency |
| Tests depending on order or shared state | Function-scoped fixtures; no module globals |
| Real network/time in unit tests | Inject clients and clocks |
| `assert a == b` with floats | `pytest.approx`, `np.testing.assert_allclose` |
| Unseeded randomness → flaky tests | Seed everything (TE-32) |
| Testing only the happy path | Parametrize failure cases (TE-04) |

## Best Practices

- One command runs the suite; CI runs it on every change (PY-62).
- Every bug fix ships with a regression test (TE-03).
- Keep unit tests under a few seconds total; separate slow integration tests with markers.
- Name tests as specifications of behavior.

## Performance

- Use session-scoped fixtures for expensive immutable setup (a loaded model, a database schema) and transactions rolled back per test.
- Run in parallel with `pytest-xdist` once tests are isolated.
- Profile slow tests with `pytest --durations=20`.

## Security

- Never put real credentials or personal data in fixtures; use generated fake data.
- Write explicit tests for authorization failures, injection attempts and path traversal (`rules/security.md`).

## Testing

This skill is itself about testing; evaluate test suites with `rules/testing.md`. If `engineering-mentor` is installed, `/engineering-mentor:testing-review` reviews a suite's adequacy; otherwise use the checklist in `rules/testing.md`.

## Production

- Keep test dependencies in a dev group, out of production images (PY-52).
- Gate merges on tests, type checks and lint; gate model promotion on evaluation tests (TE-34).

## Exercises

1. **(Beginner)** Parametrize tests for a `slugify` function, including Unicode and empty strings.
2. **(Intermediate)** Replace a `patch`-heavy test with a fake injected through the constructor.
3. **(Intermediate)** Add a Hypothesis property test that finds a bug in a provided `merge_intervals` function.
4. **(Advanced)** Write behavioral tests for a sentiment model: negation flips direction, adding neutral words does not change the label.

## Mini Projects

Add a complete test suite to the CSV analyzer (`context/projects/beginner.md`, B2): ≥ 85% branch coverage, malformed-row cases, Hypothesis tests for type inference, and a comparison test against pandas.

## Official Documentation

- pytest: https://docs.pytest.org/ · unittest.mock: https://docs.python.org/3/library/unittest.mock.html
- Hypothesis: https://hypothesis.readthedocs.io/ · coverage.py: https://coverage.readthedocs.io/
- FastAPI testing: https://fastapi.tiangolo.com/tutorial/testing/

Last verified: listed in `context/official-documentation.md`; run `scripts/check_doc_links.py` to re-verify.

## Related Skills

- `python-project-architecture` — designing for testability.
- `python-backend` — API and database testing details.
- `model-evaluation` — statistical evaluation of models, beyond unit tests.
- `llm-engineering` — evaluating LLM features.
