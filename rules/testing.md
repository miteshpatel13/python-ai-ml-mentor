# Testing (`TE`)

If `engineering-mentor` is installed, its Testing Standards and `testing-review` skill define the general strategy; these rules add Python and ML specifics.

## General

- **TE-01 (MUST)** pytest is the runner unless the project uses something else. Tests are deterministic, isolated, and runnable with one command.
- **TE-02 (MUST)** Test behavior, not implementation: assert outputs, raised errors and side effects at boundaries. A test that only asserts a mock was called is not sufficient on its own.
- **TE-03 (MUST)** Every bug fix adds a regression test that fails before the fix.
- **TE-04 (MUST)** Cover failure paths: invalid input, missing resources, permission denied, dependency failure (timeouts, exceptions), and boundary values — not only the happy path.
- **TE-05 (SHOULD)** Use fixtures for setup, `pytest.mark.parametrize` for input tables, `tmp_path` for files, and `monkeypatch` for environment. Mock only I/O boundaries (HTTP, database, clock, model APIs); keep pure logic real.
- **TE-06 (SHOULD)** Use property-based tests (Hypothesis) for parsers, transformations and numerical code with clear invariants.
- **TE-07 (SHOULD)** Integration tests run against real dependencies in containers (PostgreSQL, Redis) rather than mocks of them. Mark them so they can run separately.
- **TE-08 (SHOULD)** Coverage is measured with branch coverage and used to find untested code, not as a target to game. Critical modules (auth, billing, feature pipelines) are expected to be well covered.

## APIs

- **TE-20 (MUST)** API tests assert status codes, the response schema, and error bodies for each documented error (400/401/403/404/409/422/429), including authorization of another user's resource.
- **TE-21 (SHOULD)** FastAPI tests override dependencies with `app.dependency_overrides` rather than patching module globals.

## ML and data

- **TE-30 (MUST)** Feature and preprocessing code has unit tests with small hand-built inputs, including missing values, unseen categories, empty inputs and extreme values.
- **TE-31 (MUST)** Pipelines have a test that fits and predicts end to end on a tiny fixture dataset, so wiring errors fail fast.
- **TE-32 (MUST)** Seed all randomness in tests; compare floats with tolerances (`pytest.approx`, `numpy.testing.assert_allclose`).
- **TE-33 (SHOULD)** Model behavior tests: invariance (a change that should not alter the prediction does not), directional expectations (a change that should raise a score does), and minimum functionality on known cases.
- **TE-34 (MUST)** A model promotion gate compares the candidate with the current model and the baseline on the same held-out data and fails on regression beyond an agreed tolerance.
- **TE-35 (SHOULD)** Training code has a smoke test that overfits a tiny batch (loss goes near zero), which catches broken gradients and label misalignment.

## LLM and RAG

- **TE-40 (MUST)** LLM features have an evaluation dataset (inputs, expected properties or reference answers) checked into the repository and run in CI as a blocking gate on changes to prompts, models, retrieval or tools (AI-53). Unit tests stub the model client; evaluations call the real one.
- **TE-41 (MUST)** Test prompt-injection and data-exfiltration cases, tool-permission boundaries, and invalid structured output handling.
- **TE-42 (SHOULD)** Retrieval has its own metrics (recall@k, MRR) on a labeled query set, separate from end-to-end answer quality.
