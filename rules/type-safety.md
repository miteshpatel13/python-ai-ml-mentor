# Type Safety (`TS`)

Python types are checked statically by a separate tool and are not enforced at runtime. These rules make both halves explicit: static types inside the code, runtime validation at the edges.

## Static typing

- **TS-01 (MUST)** All public functions, methods and class attributes are annotated, including return types (`-> None` included).
- **TS-02 (MUST)** A type checker runs in CI: mypy (`strict = true` for new packages) or Pyright (`typeCheckingMode = "strict"` or `"standard"` for legacy code). New code does not add errors to the baseline.
- **TS-03 (MUST)** Use built-in generics and union syntax for supported versions: `list[int]`, `dict[str, float]`, `int | None`. Do not import `List`, `Dict`, `Optional` in new code.
- **TS-04 (SHOULD)** Prefer precise types to `Any`. When `Any` is unavoidable (an untyped third-party library), confine it to an adapter module and return typed values from it.
- **TS-05 (SHOULD)** Use `Protocol` for dependencies you inject (repositories, clients, model runners), so tests can substitute fakes without inheritance.
- **TS-06 (SHOULD)** Use `TypedDict` for dict-shaped data you do not own (JSON payloads), `dataclass` for internal values, and Pydantic models where you also need runtime validation.
- **TS-07 (SHOULD)** Use `Literal` and `Enum` for closed sets of values; `NewType` for IDs that must not be mixed up (`UserId`, `OrderId`).
- **TS-08 (SHOULD)** On Python 3.12+, prefer PEP 695 syntax for generics (`def first[T](xs: list[T]) -> T`, `type Vector = list[float]`) in new code when the whole project targets 3.12+.
- **TS-09 (MUST)** `# type: ignore` carries an error code and a reason: `# type: ignore[arg-type]  # pandas-stubs gap, see issue #123`.

## Runtime validation

- **TS-20 (MUST)** Validate every external input at the boundary: HTTP bodies, query params, CLI args, environment config, message payloads, files, and LLM outputs. Pydantic v2 models (or the project's equivalent) are the default.
- **TS-21 (MUST)** Configuration is loaded once into a typed settings object (for example `pydantic-settings`), validated at startup, and fails fast on missing or malformed values.
- **TS-22 (MUST)** Structured LLM output is parsed into a model and validated; on failure the code retries with a bounded budget or returns a controlled error. It never `eval`s or trusts free text.

## Data and arrays

- **TS-30 (SHOULD)** For array code, document shapes and dtypes in docstrings (`x: (batch, seq_len, d_model) float32`). Use `numpy.typing.NDArray[np.float32]` where it helps.
- **TS-31 (SHOULD)** For DataFrames that cross module boundaries, validate the schema (column names, dtypes, nullability, ranges) with a schema library or explicit checks at load time.
