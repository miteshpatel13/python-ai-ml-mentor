---
name: python-project-architecture
description: Structure Python applications and libraries for teams — src layout, pyproject.toml, dependency groups and lock files (uv, Poetry, pip-tools), layered and feature-based module design, SOLID and design patterns in idiomatic Python, dependency injection with Protocols, configuration with pydantic-settings, logging setup, Ruff/mypy/pytest/pre-commit tooling, and decision records. Use when starting a Python project, restructuring a growing codebase, setting up tooling and CI, or reviewing module boundaries.
---

# Python Project Architecture

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Give every Python project a structure that keeps business logic testable, dependencies explicit, tooling automatic and change cheap — without the ceremony of enterprise frameworks.

## Scope

**In scope:** layout, packaging, module boundaries, design patterns, DI, configuration, tooling, CI basics, decision records.

**Out of scope:** FastAPI/SQLAlchemy specifics (`python-backend`); test techniques (`python-testing`); ML pipeline structure (`machine-learning`, `mlops`); deployment (`model-deployment`).

## When to Use

- New repository or service; a script that is turning into an application.
- "Where should this code go?", circular imports, untestable modules.
- Setting up Ruff, mypy, pytest, pre-commit and CI.

## Prerequisites

`python-foundation`; `python-advanced` recommended (Protocols, context managers).

## Learning Objectives

1. Create a `src/`-layout project with `pyproject.toml`, dependency groups and a lock file.
2. Separate transport, services, domain and infrastructure, and explain dependency direction.
3. Inject dependencies through constructors and `Protocol` types; replace them in tests.
4. Load configuration once into a typed settings object.
5. Configure lint, format, type checking, tests and pre-commit, and run them in CI.
6. Apply SOLID and common patterns idiomatically, and recognize overengineering.

## Core Concepts

**src layout.** Code in `src/<package>/` forces tests to import the installed package, catching packaging errors early and preventing accidental imports from the working directory.

**pyproject.toml** is the single project manifest (PEP 621 metadata, build backend, tool config). Lock files (`uv.lock`, `poetry.lock`, `requirements.txt` with hashes) make installs reproducible (`rules/python-coding-standards.md` PY-50).

**Layers and dependency direction** (`rules/architecture.md` AR-01): transport → services → domain; services depend on repository/client **interfaces**; infrastructure implements them. The domain has no I/O and no framework imports, so it is fast to test.

**Dependency injection in Python** is plain: pass collaborators into constructors or functions. `typing.Protocol` defines the interface structurally, so a fake needs no inheritance. A small composition root (`main.py`, an app factory) wires real implementations.

**SOLID, the Python way.** Single responsibility: small modules and functions. Open/closed: add behavior via new functions or registry entries, not `if type == ...` chains. Liskov: subclasses honor contracts (or prefer composition). Interface segregation: small Protocols. Dependency inversion: services depend on Protocols.

**Patterns that pay off in Python:** strategy (pass a function or Protocol), repository (data access behind an interface), adapter (wrap third-party SDKs), factory (app/model factories), registry (plugins via decorator), unit of work (transaction scope). Patterns to avoid by default: deep inheritance hierarchies, singletons via metaclass, service locators, abstract base classes with one implementation.

**Configuration** is read once at startup into a typed, validated object (`rules/type-safety.md` TS-21), then passed down.

## Implementation

Project skeleton:

```text
billing-service/
├── pyproject.toml
├── uv.lock
├── src/billing/
│   ├── __init__.py
│   ├── main.py            # composition root / app factory
│   ├── config.py
│   ├── domain/invoice.py  # entities, pure rules, domain errors
│   ├── services/invoicing.py
│   ├── repositories/invoices.py
│   └── clients/payments.py
└── tests/{unit,integration}/
```

`pyproject.toml` (uv-managed, tools configured in one place):

```toml
[project]
name = "billing"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["pydantic>=2", "pydantic-settings>=2"]

[dependency-groups]
dev = ["pytest", "pytest-cov", "mypy", "ruff", "pre-commit"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.ruff]
line-length = 100
[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP", "SIM", "S", "N", "RUF"]
[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101"]   # assert is fine in tests

[tool.mypy]
strict = true

[tool.pytest.ini_options]
addopts = "-q --strict-markers"
testpaths = ["tests"]
```

Configuration:

```python
# src/billing/config.py
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="BILLING_", env_file=".env", extra="ignore")

    database_url: str
    payments_api_key: SecretStr
    request_timeout_seconds: float = 5.0
```

Domain, service and Protocol-based dependency injection:

```python
# src/billing/domain/invoice.py
from dataclasses import dataclass
from decimal import Decimal


class InvoiceError(Exception):
    pass


@dataclass(frozen=True)
class Invoice:
    id: str
    customer_id: str
    amount: Decimal
    paid: bool = False

    def mark_paid(self) -> "Invoice":
        if self.paid:
            raise InvoiceError(f"invoice {self.id} already paid")
        return Invoice(self.id, self.customer_id, self.amount, paid=True)


# src/billing/services/invoicing.py
from typing import Protocol

from billing.domain.invoice import Invoice, InvoiceError


class InvoiceRepository(Protocol):
    def get(self, invoice_id: str) -> Invoice | None: ...
    def save(self, invoice: Invoice) -> None: ...


class PaymentGateway(Protocol):
    def charge(self, customer_id: str, amount: str, idempotency_key: str) -> str: ...


class InvoicingService:
    def __init__(self, repo: InvoiceRepository, payments: PaymentGateway) -> None:
        self._repo = repo
        self._payments = payments

    def pay(self, invoice_id: str) -> Invoice:
        invoice = self._repo.get(invoice_id)
        if invoice is None:
            raise InvoiceError(f"invoice {invoice_id} not found")
        self._payments.charge(invoice.customer_id, str(invoice.amount), idempotency_key=f"invoice-{invoice.id}")
        paid = invoice.mark_paid()
        self._repo.save(paid)
        return paid
```

Test with fakes — no mocking library needed:

```python
from decimal import Decimal

from billing.domain.invoice import Invoice
from billing.services.invoicing import InvoicingService


class FakeRepo:
    def __init__(self, *invoices: Invoice) -> None:
        self.items = {i.id: i for i in invoices}
    def get(self, invoice_id: str) -> Invoice | None:
        return self.items.get(invoice_id)
    def save(self, invoice: Invoice) -> None:
        self.items[invoice.id] = invoice


class FakePayments:
    def __init__(self) -> None:
        self.calls: list[str] = []
    def charge(self, customer_id: str, amount: str, idempotency_key: str) -> str:
        self.calls.append(idempotency_key)
        return "ch_1"


def test_pay_marks_invoice_paid_and_charges_once() -> None:
    repo, payments = FakeRepo(Invoice("i1", "c1", Decimal("10.00"))), FakePayments()
    paid = InvoicingService(repo, payments).pay("i1")
    assert paid.paid and repo.items["i1"].paid
    assert payments.calls == ["invoice-i1"]
```

pre-commit (`.pre-commit-config.yaml`) using the official hook repositories, pinned with `pre-commit autoupdate`:

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: <pin with pre-commit autoupdate>
    hooks:
      - id: ruff-check
        args: [--fix]
      - id: ruff-format
```

## Advanced Topics

- **Feature-first packages** (`billing/invoices/`, `billing/refunds/`) each with their own layers once the codebase grows (AR-03).
- **Import boundaries** enforced with a tool such as import-linter in CI.
- **Monorepos** with uv workspaces for shared libraries (for example shared feature code between training and serving, AR-30).
- **Plugin systems** via entry points (`[project.entry-points]`).
- **Architecture decision records**: `docs/decisions/<number>-<title>.md` in your repository, with context, options, decision, consequences (AR-41).

## Common Mistakes

| Mistake | Fix |
|---|---|
| Flat layout importing from CWD; tests pass, install fails | `src/` layout (PY-10) |
| `utils.py`/`helpers.py` dumping grounds | Name modules by responsibility |
| Business logic in route handlers or ORM models | Move to services (AR-02) |
| Module-level clients/connections created at import | Create in the composition root (AR-04) |
| Circular imports between layers | Fix dependency direction; move shared types to the domain |
| `os.environ[...]` scattered everywhere | One `Settings` object (AR-10) |
| Abstract base class for every class | Protocol only where you substitute implementations |
| Unpinned dependencies in production | Lock file (PY-50) |

## Best Practices

- Start with one package and clear layers; split into services only for a measured need (AR-40).
- Automate quality: Ruff, type checker, pytest in pre-commit and CI (PY-60, PY-62).
- Keep the composition root the only place that knows concrete implementations.
- Record significant decisions.

## Performance

- Import time matters for CLIs and serverless: avoid heavy imports at module top level in entry points; measure with `python -X importtime`.
- Lazy-load heavy optional dependencies (ML frameworks) inside the functions that need them.

## Security

- Secrets as `SecretStr` in settings, never logged (`rules/security.md` SE-20).
- `.env` is for local development only and is git-ignored; commit `.env.example` with placeholder values.
- Add `pip-audit` (or equivalent) to CI (SE-40).

## Testing

- Unit tests for domain and services with fakes; integration tests for repositories against real databases; a few end-to-end tests through the transport layer (`rules/testing.md`).
- Architecture tests (import-linter) to keep layers honest in larger codebases.

## Production

- Reproducible builds from the lock file; the same artifact moves through environments.
- One entry point per process type (API, worker, CLI), each wiring dependencies explicitly.
- Logging configured once at the entry point (PY-32).

## Exercises

1. **(Beginner)** Convert a single-file script into a `src/` package with `pyproject.toml` and one test.
2. **(Intermediate)** Introduce a `Protocol` for a third-party client and write a fake for tests.
3. **(Intermediate)** Configure Ruff, mypy strict and pytest; fix all issues in a small codebase.
4. **(Advanced)** Split a 2,000-line module into feature packages; add import-linter contracts and a decision record.

## Mini Projects

Refactor the CLI expense tracker (`context/projects/beginner.md`, B1) into layers with a repository Protocol and two implementations (JSON file and SQLite), selected by configuration.

## Official Documentation

- Packaging guide: https://packaging.python.org/ · uv: https://docs.astral.sh/uv/ · pip: https://pip.pypa.io/
- Ruff: https://docs.astral.sh/ruff/ · mypy: https://mypy.readthedocs.io/ · Pyright: https://microsoft.github.io/pyright/
- pytest: https://docs.pytest.org/ · pre-commit: https://pre-commit.com/
- typing (Protocol): https://docs.python.org/3/library/typing.html · Logging HOWTO: https://docs.python.org/3/howto/logging.html
- Pydantic: https://pydantic.dev/docs/validation/latest/get-started/

Last verified: Pydantic docs location verified 2026-12-17; others listed in `context/official-documentation.md`.

## Related Skills

- `python-backend` — FastAPI and SQLAlchemy inside this structure.
- `python-testing` — testing each layer.
- `python-performance` — import time and runtime optimization.
- `mlops` — structure of ML pipelines and shared feature packages.
