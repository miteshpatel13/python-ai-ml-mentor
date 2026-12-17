# Python Coding Standards (`PY`)

Baseline references: PEP 8 (style), PEP 257 (docstrings), PEP 484 and later typing PEPs. Where a project already configures a formatter or linter, its configuration wins over the defaults below.

## Version

- **PY-01 (MUST)** Target a Python version that is supported upstream (bugfix or security status on the Python devguide versions page). Do not start new work on an end-of-life version. As verified on 2026-12-17, 3.10 and older are end-of-life.
- **PY-02 (SHOULD)** For ML stacks, pick the newest supported Python for which every critical wheel (PyTorch, CUDA builds, compiled extensions) is published. Check each library's install page; do not assume.
- **PY-03 (MUST)** Declare the version in `pyproject.toml` (`requires-python`) and pin it in CI and the container image.

## Layout and naming

- **PY-10 (MUST)** Use a `src/` layout for packages (`src/<package>/`), tests in `tests/`. Applications may use a flat package, but never import from the working directory implicitly.
- **PY-11 (MUST)** `snake_case` for functions, variables and modules; `PascalCase` for classes; `UPPER_SNAKE_CASE` for constants; a leading underscore for module-private names.
- **PY-12 (SHOULD)** Names describe intent and unit: `timeout_seconds`, `price_inr_paise`, `learning_rate`, not `t`, `p`, `lr2`. Short names are fine for loop indices and well-known math (`x`, `y`, `X_train`).
- **PY-13 (SHOULD)** Functions do one thing and fit on a screen. Over ~40 lines or more than ~5 parameters is a signal to split or introduce a parameter object (a dataclass or Pydantic model).

## Errors

- **PY-20 (MUST)** Never use a bare `except:` or `except Exception: pass`. Catch the narrowest exception you can handle; let the rest propagate.
- **PY-21 (MUST)** Preserve causes: `raise DomainError("...") from exc`.
- **PY-22 (SHOULD)** Define a small exception hierarchy per package (`class BillingError(Exception)`), and map it to transport errors (HTTP status) only at the boundary.
- **PY-23 (MUST)** Release resources with context managers (`with`, `async with`), never by hoping `__del__` runs.
- **PY-24 (MUST NOT)** Use `assert` for runtime validation of input. Assertions are removed under `python -O`.

## Logging

- **PY-30 (MUST)** Use `logging` (or `structlog` if the project does), never `print`, in library and service code. Get loggers with `logging.getLogger(__name__)`.
- **PY-31 (MUST)** Use lazy formatting (`logger.info("loaded %d rows", n)`) and never log secrets, tokens, full prompts containing personal data, or raw request bodies.
- **PY-32 (SHOULD)** Services log structured (JSON) with a correlation ID; configure logging once at the entry point, never in imported modules.

## Mutability and defaults

- **PY-40 (MUST)** Never use a mutable default argument (`def f(items=[])`). Use `None` and create inside, or `field(default_factory=list)`.
- **PY-41 (SHOULD)** Prefer immutable data (`@dataclass(frozen=True)`, tuples) for values passed between layers.

## Dependencies

- **PY-50 (MUST)** Declare dependencies in `pyproject.toml` and commit a lock file (`uv.lock`, `poetry.lock`, or a hashed `requirements.txt` from `pip-tools`). Production installs are reproducible from the lock.
- **PY-51 (MUST)** Every new dependency has a reason: what it replaces, its maintenance status, its license, and its size. Prefer the standard library when it is adequate.
- **PY-52 (MUST)** Separate runtime, dev and optional extras (`[project.optional-dependencies]` or dependency groups). Do not ship test tools or notebooks in the production image.

## Tooling

- **PY-60 (SHOULD)** Ruff for linting and formatting, mypy or Pyright for type checking, pytest for tests, coverage.py for coverage, pre-commit to run them before commit. Use the project's existing tools if it already has them.
- **PY-61 (SHOULD)** A minimal Ruff baseline: `select = ["E", "F", "W", "I", "B", "UP", "SIM", "S", "N", "RUF"]`, extended deliberately. `S` (bandit rules) catches `eval`, `pickle`, `subprocess(shell=True)` and hard-coded passwords.
- **PY-62 (MUST)** CI runs format check, lint, type check and tests on every change, and fails on errors.

## Docstrings and comments

- **PY-70 (SHOULD)** Public modules, classes and functions have docstrings (PEP 257) that state purpose, parameters, return value, raised exceptions, and units. Use one docstring style per project (Google or NumPy).
- **PY-71 (SHOULD)** Comments explain *why*, not *what*. Delete commented-out code.

## Notebooks

- **PY-80 (SHOULD)** Notebooks are for exploration and reporting. Logic that will be reused or deployed moves into a package with tests; the notebook imports it.
- **PY-81 (MUST)** Clear outputs that contain secrets or personal data before committing; never commit credentials in notebook cells.
